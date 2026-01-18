from __future__ import annotations
import abc
import blinker
import typing
import numpy as np
import uuid
import pyqtgraph as pg
from PySide6 import QtCore
from PySide6.QtWidgets import QLabel, QWidget, QVBoxLayout, QApplication
import zmq
import threading
import sys
import time
import cv2


class CameraViewer(QWidget):
    def __init__(
        self,
        camera: Camera,
    ):
        super().__init__()
        self.camera = camera
        self.imageView = pg.ImageView()

        self.fpsLabel = QLabel("FPS: 0", self.imageView)
        self.fpsLabel.setStyleSheet(
            "background: rgba(0,0,0,150); color: white; padding: 2px;"
        )
        self.fpsLabel.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignTop)
        self.fpsLabel.move(10, 10)

        # self.exposureLabel = QLabel("Exposure: 0", self.imageView)
        # self.exposureLabel.setStyleSheet(
        #     "background: rgba(0,0,0,150); color: white; padding: 2px;"
        # )
        # self.exposureLabel.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignTop)
        # self.exposureLabel.move(10, 30)

        self.imageView.ui.histogram.hide()  # Hide histogram panel if unwanted
        self.imageView.ui.roiBtn.hide()  # Hide ROI button if unwanted
        self.imageView.ui.menuBtn.hide()  # Hide the menu button

        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.updateFrame)
        self.timer.start(1000 / max(self.camera.getFrameRate(), 1))

        layout = QVBoxLayout(self)
        layout.addWidget(self.imageView)

    def updateFrame(self):
        frame = self.camera.capture().astype(np.float32)

        # frame = self.camera.exposureFrame.astype(np.float32)
        # Detect local bright spot using convolution
        # threshold = 4000
        # kernel = np.ones((11, 11), dtype=np.float32)
        # frameConvolved = cv2.filter2D(frame, -1, kernel)
        # _, mask = cv2.threshold(frameConvolved, threshold, 255, cv2.THRESH_BINARY)
        # countOverExposed = cv2.countNonZero(mask)
        # if countOverExposed > 1:
        #     print(f"Overexposed {countOverExposed}")

        self.imageView.setImage(frame, autoLevels=False)
        self.fpsLabel.setText(f"FPS: {self.camera.getFrameRate()}")
        # self.exposureLabel.setText(
        #     f"Exposure: {np.sum(frame)}\nMaxConv: {np.max(frameConvolved)}\nCountOverexposed: {countOverExposed}\nMaxPixel: {np.max(frame)}"  # np.quantile(frame, 0.999)
        # )
        self.fpsLabel.adjustSize()
        # self.exposureLabel.adjustSize()
        self.imageView.update()
        self.timer.setInterval(1000 / max(self.camera.getFrameRate(), 1))


class Camera(abc.ABC):
    signalFrameAcquired = blinker.Signal("Frame Acquired")

    def __init__(
        self,
        *,
        cameraAddress: str,
        frameSize: typing.Tuple[int, int],
    ):
        self.UID = str(uuid.uuid4())
        self.cameraAddress = cameraAddress
        self.frameSize = frameSize
        self.currentFrame = np.zeros(self.frameSize)
        self.running = False
        self.frameRate = 0

    @abc.abstractmethod
    def connect(self):
        pass

    @abc.abstractmethod
    def release(self):
        pass

    @abc.abstractmethod
    def updateFrame(self):
        pass

    def capture(self):
        return self.currentFrame.copy()

    def getFrameRate(self):
        return self.frameRate


class DetectorCamera(Camera):
    signalFrameOverexposed = blinker.Signal("Overexposed")
    signalSpectrumAcquired = blinker.Signal("Spectrum Acquired")

    def __init__(
        self,
        *,
        cameraAddress: str,
        frameSize: typing.Tuple[int, int],
    ):
        super().__init__(
            cameraAddress=cameraAddress,
            frameSize=frameSize,
        )
        self.accumulating = False
        self.accumulatedImage = np.zeros(self.frameSize)
        self.accumCount = 0
        self.acquiringSpectrum = False
        # For exposure check
        self.exposureFrame = np.zeros(self.frameSize)
        self.exposureFrameCount = 0

    @abc.abstractmethod
    def startAccum(self):
        pass

    @abc.abstractmethod
    def stopAccum(self):
        pass

    @abc.abstractmethod
    def clearAccum(self):
        pass

    def startCameraAcquisition(
        self,
        nFrames: int,
    ):
        def acquireSpectrumThread():
            self.clearAccum()
            self.startAccum()
            while self.accumCount < nFrames and self.acquiringSpectrum:
                time.sleep(0.001)
            self.stopAccum()
            counts = self.getAccum()
            self.signalSpectrumAcquired.send(counts)

        self.acquiringSpectrum = True
        thread = threading.Thread(target=acquireSpectrumThread)
        thread.start()

    def stopCameraAcquisition(self):
        self.acquiringSpectrum = False

    def exposureCheck(
        self,
        frame: np.array,
    ):
        frame = frame.astype(np.float32)
        # Detect local bright spot using convolution
        threshold = 4000  # 1 second exposure time
        kernel = np.ones((11, 11), dtype=np.float32)
        frameConvolved = cv2.filter2D(frame, -1, kernel)
        _, mask = cv2.threshold(frameConvolved, threshold, 255, cv2.THRESH_BINARY)
        countOverExposed = cv2.countNonZero(mask)
        if countOverExposed > 1:
            self.signalFrameOverexposed.send(self.UID)

    def getAccum(self):
        return self.accumulatedImage.copy()


class ZeroMQNetworkViewer(DetectorCamera):
    def connect(self):
        self.context = zmq.Context()
        self.socket = self.context.socket(zmq.SUB)
        self.socket.connect(self.cameraAddress)
        self.socket.setsockopt_string(zmq.SUBSCRIBE, "")
        self.frameCount = 0

        # Start frame acquisition
        self.running = True
        self.signalFrameAcquired.connect(self.updateFrame)
        self.cameraThread = threading.Thread(target=self.__run)
        self.cameraThread.start()

        # Auto update frame rate
        self.frameRateThread = threading.Thread(target=self.__updateFrameRate)
        self.frameRateThread.start()

    def release(self):
        self.running = False
        self.socket.close()
        self.context.term()

    def __run(self):
        while self.running:
            try:
                msg = self.socket.recv(flags=zmq.NOBLOCK)
                if len(msg) != self.frameSize[0] * self.frameSize[1]:
                    msg = self.socket.recv(flags=zmq.NOBLOCK)
                self.signalFrameAcquired.send(msg)
            except zmq.Again:
                continue

    def __updateFrameRate(self):
        while self.running:
            self.frameRate = self.frameCount
            self.frameCount = 0
            time.sleep(1.0)

    def updateFrame(
        self,
        frameDataMsg,
    ):
        self.frameCount += 1
        self.exposureFrameCount += 1
        frame = np.frombuffer(frameDataMsg, dtype=np.uint8).reshape(self.frameSize)
        self.currentFrame = frame
        self.exposureFrame += frame
        if self.accumulating:
            self.accumulatedImage += frame
            self.accumCount += 1
        if self.exposureFrameCount >= 73:
            self.exposureFrameCount = 0
            self.exposureCheck(self.exposureFrame)
            # self.currentFrame = self.exposureFrame  # For debug
            self.exposureFrame = np.zeros(self.frameSize)

    def startAccum(self):
        self.accumulating = True

    def stopAccum(self):
        self.accumulating = False

    def clearAccum(self):
        self.accumulatedImage = np.zeros(self.frameSize)
        self.accumCount = 0
