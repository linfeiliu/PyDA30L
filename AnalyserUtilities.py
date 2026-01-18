import Config
import SESUtilities
import DA30Utilities
import os
import configparser
import dataclasses
import typing
import threading
import blinker
import h5py
import numpy as np
from datetime import datetime
import uuid
import abc


@dataclasses.dataclass
class SESSpectrumRegion:
    lensMode: str
    passEnergy: float
    acquisitionMode: typing.Literal["Fixed", "Swept"]
    dwellTime: float  # [ms]
    centreEnergy: typing.Optional[float] = 0.0
    highEnergy: typing.Optional[float] = 0.0  # For Swept mode
    lowEnergy: typing.Optional[float] = 0.0  # For Swept mode
    energyStep: typing.Optional[float] = 0.0  # For Swept mode


class DA30Analyser:
    signalDeflectionAngleSet = blinker.Signal("DeflectionAngleSet")
    signalRegionFinished = blinker.Signal("RegionFinished")

    def __init__(
        self,
        *,
        SESWrapperDLLPath: str = Config.SESWrapperDLLPath,
        SESDirPath: str = Config.SESDirPath,
        SESInstrumentDLLPath: str = Config.SESInstrumentDLLPath,
        SESInstrumentParametersPath: str = Config.SESInstrumentParametersPath,
        LuaDLLPath: str = Config.LuaDLLPath,
        DA30DLLPath: str = Config.DA30DLLPath,
        LensTableDirPath: str = Config.LensTableDirPath,
        DeflectorEnabled: bool = Config.DeflectorEnabled,
    ):
        self.UID = str(uuid.uuid4())
        self.SESWrapperDLLPath = SESWrapperDLLPath
        self.SESDirPath = SESDirPath
        self.SESInstrumentDLLPath = SESInstrumentDLLPath
        self.SESInstrumentParametersPath = SESInstrumentParametersPath
        self.LuaDLLPath = LuaDLLPath
        self.DA30DLLPath = DA30DLLPath
        self.LensTableDirPath = LensTableDirPath
        self.DeflectorEnabled = DeflectorEnabled

        self.SES = SESUtilities.SESWrapper(SESWrapperDLLPath=self.SESWrapperDLLPath)
        if self.DeflectorEnabled:
            self.DA30 = DA30Utilities.DA30Wrapper(
                LuaDLLPath=self.LuaDLLPath,
                DA30DLLPath=self.DA30DLLPath,
                LensTableDirPath=self.LensTableDirPath,
            )

    def initialize(
        self,
        *,
        elementSet: str,
    ):
        # Turn off SES Detector Viewer
        iniDetectorGraph = os.path.join(
            self.SESDirPath,
            "ini",
            "DetectorGraph.ini",
        )
        config = configparser.ConfigParser()
        config.read(iniDetectorGraph)
        self.save_direct_viewer = config["global"]["direct_viewer"]
        self.save_network_viewer = config["global"]["network_viewer"]
        config["global"]["direct_viewer"] = "false"
        config["global"]["network_viewer"] = "true"
        with open(iniDetectorGraph, "w") as configfile:
            config.write(configfile)

        self.SES.SetProperty("lib_working_dir", self.SESDirPath)
        self.SES.SetProperty("instrument_library", self.SESInstrumentDLLPath)
        self.SES.Initialize()
        self.SES.LoadInstrument(self.SESInstrumentParametersPath)
        self.SES.SetProperty("element_set", elementSet)

        self.__deflectorThetaX = 0.0
        self.__deflectorThetaY = 0.0

    def finalize(self):
        self.SES.Finalize()

        # Turn on SES Detector Viewer
        iniDetectorGraph = os.path.join(
            self.SESDirPath,
            "ini",
            "DetectorGraph.ini",
        )
        config = configparser.ConfigParser()
        config.read(iniDetectorGraph)
        self.save_direct_viewer = config["global"]["direct_viewer"]
        self.save_network_viewer = config["global"]["network_viewer"]
        config["global"]["direct_viewer"] = "true"
        config["global"]["network_viewer"] = "true"
        with open(iniDetectorGraph, "w") as configfile:
            config.write(configfile)

    def setLensMode(
        self,
        lensMode: str,
    ):
        self.SES.SetProperty(
            "lens_mode",
            lensMode,
        )

    def setPassEnergy(
        self,
        passEnergy: float,
    ):
        self.SES.SetProperty(
            "pass_energy",
            passEnergy,
        )

    def setDeflectionAngles(
        self,
        *,
        lensMode: str,
        thetaX: float,  # [deg], parallel to analyser entrance slit.
        thetaY: float,  # [deg], perpendicular to analyser entrance slit.
        operationUID: str = None,
    ):
        if not self.DeflectorEnabled:
            raise RuntimeError("Deflector control is not enabled.")

        tempLensTablePath = os.path.join(
            self.LensTableDirPath,
            "tmpLensmode.txt",
        )
        thetaX, thetaY = self.DA30.createLensTable(
            lensMode=lensMode,
            filePath=tempLensTablePath,
            thetaX=thetaX,
            thetaY=thetaY,
            passEnergy=1.0,  # All voltages loaded into SES are for 1 eV pass energy, and scaled for all defined pass energies.
        )
        self.SES.LoadLensTable(
            lensMode,
            tempLensTablePath,
        )

        self.__deflectorThetaX = thetaX
        self.__deflectorThetaY = thetaY

        self.signalDeflectionAngleSet.send(
            self,
            UID=operationUID,
        )

    def getDeflectionAngles(self):
        if not self.DeflectorEnabled:
            raise RuntimeError("Deflector control is not enabled.")

        return self.__deflectorThetaX, self.__deflectorThetaY

    def startSESAcquisition(
        self,
        spectrumRegion: SESSpectrumRegion,
        operationUID: str = None,
    ):
        try:
            self.SES.WaitForRegionReady(1000)
        except SESUtilities.SESError.ERR_TIMEOUT:
            print("Please wait until the current acquisition is complete")
            return

        """!!! Check if the lens mode is consistent with deflector before proceeding !!!"""
        self.setLensMode(spectrumRegion.lensMode)
        self.setPassEnergy(spectrumRegion.passEnergy)
        match spectrumRegion.acquisitionMode:
            case "Fixed":
                analyserRegion = SESUtilities.AnalyserRegion({})
                analyserRegion.fixed_ = True
                analyserRegion.centerEnergy_ = spectrumRegion.centreEnergy
                analyserRegion.dwellTime_ = spectrumRegion.dwellTime
            case "Swept":
                analyserRegion = SESUtilities.AnalyserRegion({})
                analyserRegion.fixed_ = False
                analyserRegion.highEnergy_ = spectrumRegion.highEnergy
                analyserRegion.lowEnergy_ = spectrumRegion.lowEnergy
                analyserRegion.energyStep_ = spectrumRegion.energyStep
                analyserRegion.dwellTime_ = spectrumRegion.dwellTime
            case _:
                raise ValueError("Invalid acquisition mode")

        self.signalRegionFinished.send(
            self,
            UID=operationUID,
            acquiredData=self.getAcquiredSESData(),
        )

    def continueSESAcquisition(self):
        self.SES.ContinueAcquisition()

    def stopSESAcquisition(
        self,
        zeroSupplies: bool = True,
    ):
        self.SES.StopAcquisition()
        if zeroSupplies:
            self.SES.ZeroSupplies()

    def getAcquiredSESData(self):
        _, nAngles = self.SES.GetAcquiredData("acq_slices")
        _, nEnergies = self.SES.GetAcquiredData("acq_channels")
        _, angles = self.SES.GetAcquiredData("acq_slice_scale", size=nAngles)

        _, energies = self.SES.GetAcquiredData("acq_channel_scale", size=nEnergies)
        _, counts = self.SES.GetAcquiredData("acq_image", size=nAngles * nEnergies)
        counts = counts.reshape((nAngles, nEnergies))

        data = {
            "angles": angles,
            "energies": energies,
            "counts": counts,
        }

        if self.DeflectorEnabled:
            data["deflectionAngles"] = self.getDeflectionAngles()

        return data
