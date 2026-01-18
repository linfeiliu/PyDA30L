import uuid
import queue
import threading
import AnalyserUtilities
import Config
import concurrent.futures
import dataclasses
import typing
from datetime import datetime
import IOUtilities
import CameraUtilities
import numpy as np
import time


@dataclasses.dataclass
class QueuedOperation:
    UID: str = dataclasses.field(
        default_factory=lambda: str(uuid.uuid4()),
        init=False,
    )


class ExperimentSession:
    def __init__(self):
        self.UID = str(uuid.uuid4())

    def initialize(self):
        self.__setupAnalyser()
        self.__setupDetectorCamera()
        self.__setupOperationsQueue()

    def __setupAnalyser(self):
        self.Analyser = AnalyserUtilities.DA30Analyser()
        # self.Analyser.signalDeflectionAngleSet.connect(self.__onOperationFinished)
        # self.Analyser.signalRegionFinished.connect(self.__onSESRegionFinished)
        self.Analyser.initialize(elementSet=Config.AnalyserElementSet)

    def __setupDetectorCamera(self):
        self.detectorCamera = CameraUtilities.ZeroMQNetworkViewer(
            cameraAddress=Config.NetworkViewerAddress,
            frameSize=Config.FrameSize,
        )
        self.detectorCamera.connect()
        self.detectorCamera.signalFrameOverexposed.connect(self.EmergencyShutoff)

    def __setupOperationsQueue(self):
        self.operationsQueue = queue.Queue()
        self.__isQueueActive = False  # Queue running
        self.__isQueueReady = True  # Ready to execute the next operation

    def _setQueueActive(
        self,
        state: bool,
    ):
        self.__isQueueActive = state

    def _setQueueReady(
        self,
        state: bool,
    ):
        self.__isQueueReady = state

    def isQueueActive(self):
        return self.__isQueueActive

    def isQueueReady(self):
        return self.__isQueueReady

    def __runQueue(self):
        while self.isQueueActive():
            if self.isQueueReady() and not self.operationsQueue.empty():
                try:
                    operation = self.operationsQueue.get(block=False)
                    operation.execute(session=self)
                except queue.Empty:
                    # Multiple threads running, break the current thread.
                    break
            else:
                time.sleep(1)

    def EmergencyShutoff(self, sender):
        if sender == self.detectorCamera.UID:
            with concurrent.futures.ThreadPoolExecutor() as executor:
                # Run all stop commands in parallel
                executor.submit(self.Analyser.SES.ZeroSupplies)
                print("Detector overexposed, the power supply has been shutoff.")

    def startQueue(self):
        self._setQueueActive(True)
        self.executionThread = threading.Thread(target=self.__runQueue)
        self.executionThread.start()

    def stopQueue(self):
        self._setQueueActive(False)

    def enqueueOperation(
        self,
        operation: QueuedOperation,
    ):
        self.operationsQueue.put(operation)

    def EmergencySTOP(self):
        with concurrent.futures.ThreadPoolExecutor() as executor:
            # Run all stop commands in parallel
            executor.submit(self.Analyser.SES.ZeroSupplies)
            executor.submit(self.Analyser.SES.StopAcquisition)

    def __onOperationStarted(
        self,
        sender,
        UID: str,
    ):
        pass

    def __onOperationFinished(
        self,
        sender,
        UID: str,
    ):
        print(f"Operation {UID} finished")
        self._setQueueReady(True)

    def __onSESRegionFinished(
        self,
        sender,
        UID: str,
        acquiredData: dict,
    ):
        print(f"Operation {UID} finished")
        # print(acquiredData)
        self.Analyser.stopSESAcquisition()
        self._setQueueReady(True)

    def finalize(self):
        self.stopQueue()
        self.Analyser.finalize()


@dataclasses.dataclass
class AcquireFixedSESSpectrum(QueuedOperation):
    lensMode: str
    passEnergy: float
    acquisitionMode: typing.Literal["Fixed", "Swept"]
    dwellTime: float  # [ms]
    centreEnergy: float

    def execute(
        self,
        session: ExperimentSession,
    ):
        self.session = session
        self.session._setQueueReady(False)
        self.startTime = datetime.now().isoformat()
        self.session.Analyser.signalRegionFinished.connect(self.__onOperationFinished)
        print(f"Acquiring spectrum [{self.UID}]")

        region = AnalyserUtilities.SESSpectrumRegion(
            lensMode=self.lensMode,
            passEnergy=self.passEnergy,
            acquisitionMode=self.acquisitionMode,
            dwellTime=self.dwellTime,
            centreEnergy=self.centreEnergy,
        )
        self.session.Analyser.startSESAcquisition(
            region,
            operationUID=self.UID,
        )

    def __onOperationFinished(
        self,
        sender,
        UID: str,
        acquiredData: dict,
    ):
        assert UID == self.UID
        print(f"Spectrum acquisition finished. [{self.UID}]")

        self.session.Analyser.stopSESAcquisition()
        self.endTime = datetime.now().isoformat()
        acquiredData.update(
            {
                "startTime": self.startTime,
                "endTime": self.endTime,
                "lensMode": self.lensMode,
                "passEnergy": self.passEnergy,
                "acquisitionMode": self.acquisitionMode,
                "dwellTime": self.dwellTime,
                "centreEnergy": self.centreEnergy,
                "method": "SES",
            },
        )

        IOUtilities.saveSESSpectrumToFile(acquiredData)

        self.session.Analyser.signalRegionFinished.disconnect(
            self.__onOperationFinished
        )
        self.session._setQueueReady(True)


@dataclasses.dataclass
class AcquireFixedCameraSpectrum(QueuedOperation):
    lensMode: str
    passEnergy: float
    acquisitionMode: typing.Literal["Fixed"]
    dwellTime: float  # [ms]
    centreEnergy: float

    def execute(
        self,
        session: ExperimentSession,
    ):
        self.session = session
        self.session._setQueueReady(False)
        self.startTime = datetime.now().isoformat()
        self.session.detectorCamera.signalSpectrumAcquired.connect(
            self.__onOperationFinished
        )
        print(f"Acquiring spectrum [{self.UID}]")

        self.session.Analyser.setLensMode(lensMode=self.lensMode)
        self.session.Analyser.setPassEnergy(passEnergy=self.passEnergy)
        self.session.Analyser.SES.SetKineticEnergy(self.centreEnergy)

        self.nFrames = (
            self.dwellTime / 1000 * max(self.session.detectorCamera.getFrameRate(), 1)
        )
        self.session.detectorCamera.startCameraAcquisition(nFrames=self.nFrames)

    def __onOperationFinished(
        self,
        counts: np.array,
    ):
        print(f"Spectrum acquisition finished. [{self.UID}]")

        self.endTime = datetime.now().isoformat()

        elementVoltages = {}
        for elementName in Config.SaveElementsList:
            _, elementVoltages[elementName] = (
                self.session.Analyser.SES.GetElementVoltage(elementName)
            )

        self.session.Analyser.SES.ZeroSupplies()

        acquiredData = {
            "angles": np.arange(Config.FrameSize[0]),
            "energies": np.arange(Config.FrameSize[1]),
            "counts": counts,
            "deflectionAngles": self.session.Analyser.getDeflectionAngles(),
            "elementVoltages": elementVoltages,
            "startTime": self.startTime,
            "endTime": self.endTime,
            "lensMode": self.lensMode,
            "passEnergy": self.passEnergy,
            "acquisitionMode": self.acquisitionMode,
            "dwellTime": self.dwellTime,
            "nFrames": self.nFrames,
            "centreEnergy": self.centreEnergy,
        }

        IOUtilities.saveCameraSpectrumToFile(acquiredData)

        self.session.detectorCamera.signalSpectrumAcquired.disconnect(
            self.__onOperationFinished
        )
        self.session._setQueueReady(True)


@dataclasses.dataclass
class SetDeflector(QueuedOperation):
    lensMode: str
    thetaX: float
    thetaY: float

    def execute(
        self,
        session: ExperimentSession,
    ):
        self.session = session
        self.session._setQueueReady(False)
        self.session.Analyser.signalDeflectionAngleSet.connect(
            self.__onOperationFinished
        )
        print(
            f"Setting deflection angles: ThetaX = {self.thetaX}, ThetaY = {self.thetaY} [{self.UID}]"
        )

        self.session.Analyser.setDeflectionAngles(
            lensMode=self.lensMode,
            thetaX=self.thetaX,
            thetaY=self.thetaY,
            operationUID=self.UID,
        )

    def __onOperationFinished(
        self,
        sender,
        UID: str,
    ):
        assert UID == self.UID
        print(f"Deflection angles set. [{self.UID}]")

        self.session.Analyser.signalDeflectionAngleSet.disconnect(
            self.__onOperationFinished
        )
        self.session._setQueueReady(True)
