import ctypes
import builtins
import typing
import numpy as np

SESWrapperVersion = "2.7.7"


class SESStruct(ctypes.Structure):
    def __init__(self, paramsDict=None):
        super().__init__()

        if paramsDict is None:
            raise ValueError("Please specify field values")
        if not isinstance(paramsDict, dict):
            raise ValueError(
                "Expected argument of type dict but got {}".format(
                    type(paramsDict.__name__)
                ),
            )

        self.paramsDict = paramsDict.copy()

        if len(self.paramsDict) == 0:
            return  # Create an empty struct as output variable.

        # for field in self.__slots__:
        #     if field not in self.paramsDict.keys():
        #         raise ValueError(f"Missing required field: {field}")

        for paramName, paramValue in self.paramsDict.items():
            setattr(self, paramName, paramValue)

    def __iter__(self):
        for paramName, _ in self._fields_:
            yield (
                paramName,
                getattr(self, paramName),
            )


class AnalyserRegion(SESStruct):
    _fields_ = [
        ("fixed_", ctypes.c_bool),
        ("highEnergy_", ctypes.c_double),  # For swept mode
        ("lowEnergy_", ctypes.c_double),  # For swept mode
        ("centerEnergy_", ctypes.c_double),
        ("energyStep_", ctypes.c_double),  # For swept mode
        ("dwellTime_", ctypes.c_int),
    ]
    __slots__ = [
        "fixed_",
        "highEnergy_",
        "lowEnergy_",
        "centerEnergy_",
        "energyStep_",
        "dwellTime_",
    ]


class DetectorRegion(SESStruct):
    _fields_ = [
        ("firstXChannel_", ctypes.c_int),
        ("lastXChannel_", ctypes.c_int),
        ("firstYChannel_", ctypes.c_int),
        ("lastYChannel_", ctypes.c_int),
        ("slices_", ctypes.c_int),
        ("adcMode_", ctypes.c_char),
    ]
    __slots__ = [
        "firstXChannel_",
        "lastXChannel_",
        "firstYChannel_",
        "lastYChannel_",
        "slices_",
        "adcMode_",
    ]


class DetectorInfo(SESStruct):
    _fields_ = [
        ("timerControlled_", ctypes.c_bool),
        ("xChannels_", ctypes.c_int),
        ("yChannels_", ctypes.c_int),
        ("maxSlices_", ctypes.c_int),
        ("maxChannels_", ctypes.c_int),
        ("frameRate_", ctypes.c_int),
        ("adcPresent_", ctypes.c_bool),
        ("discPresent_", ctypes.c_bool),
    ]
    __slots__ = [
        "timerControlled_",
        "xChannels_",
        "yChannels_",
        "maxSlices_",
        "maxChannels_",
        "frameRate_",
        "adcPresent_",
        "discPresent_",
    ]


class SESError:
    __slots__ = [
        "errors",
        "ERR_OK",
        "ERR_UNKNOWN",
        "ERR_FAIL",
        "ERR_NOT_INITIALIZED",
        "ERR_NOT_APPLICABLE",
        "ERR_PARAMETER_NOT_FOUND",
        "ERR_INDEX",
        "ERR_INCORRECT_ELEMENT_SET",
        "ERR_INCORRECT_LENS_MODE",
        "ERR_INCORRECT_PASS_ENERGY",
        "ERR_INCORRECT_ANALYZER_REGION",
        "ERR_INCORRECT_DETECTOR_REGION",
        "ERR_READONLY",
        "ERR_NO_INSTRUMENT",
        "ERR_ACQUIRING",
        "ERR_INITIALIZE_FAIL",
        "ERR_LOAD_LIBRARY",
        "ERR_OPEN_INSTRUMENT",
        "ERR_QT_RUNNING",
        "ERR_INVALID_DIR",
        "ERR_WRONG_SIZE",
        "ERR_TIMEOUT",
        "ERR_NOT_IMPLEMENTED",
    ]

    def __init__(self):
        self.errors = {
            0: (
                "ERR_OK",
                "Normal return code indicating success",
            ),
            -1: (
                "ERR_UNKNOWN",
                "Unknown error",
            ),
            -2: (
                "ERR_FAIL",
                "Operation failed",
            ),
            -3: (
                "ERR_NOT_INITIALIZED",
                "Library has not been properly initialized",
            ),
            -4: (
                "ERR_NOT_APPLICABLE",
                "Property or data parameter access not applicable",
            ),
            -5: (
                "ERR_PARAMETER_NOT_FOUND",
                "Parameter string was not found",
            ),
            -6: (
                "ERR_INDEX",
                "Index out-of-range",
            ),
            -7: (
                "ERR_INCORRECT_ELEMENT_SET",
                "The selected element set could not be set",
            ),
            -8: (
                "ERR_INCORRECT_LENS_MODE",
                "The selected lens mode is not available",
            ),
            -9: (
                "ERR_INCORRECT_PASS_ENERGY",
                "The selected pass energy is not available",
            ),
            -10: (
                "ERR_INCORRECT_ANALYZER_REGION",
                "Error in analyzer region settings",
            ),
            -11: (
                "ERR_INCORRECT_DETECTOR_REGION",
                "Error in detector region settings",
            ),
            -12: (
                "ERR_READONLY",
                "Attempted to access a read-only variable or data parameter",
            ),
            -13: (
                "ERR_NO_INSTRUMENT",
                "No instrument is loaded",
            ),
            -14: (
                "ERR_ACQUIRING",
                "Acquisition in progress",
            ),
            -15: (
                "ERR_INITIALIZE_FAIL",
                "Error in call to function GDS_Initialize()",
            ),
            -16: (
                "ERR_LOAD_LIBRARY",
                "Could not load the instrument library",
            ),
            -17: (
                "ERR_OPEN_INSTRUMENT",
                "Could not open the instrument configuration file",
            ),
            -18: (
                "ERR_QT_RUNNING",
                "QT is running",
            ),
            -19: (
                "ERR_INVALID_DIR",
                "Invalid SES directory",
            ),
            -20: (
                "ERR_WRONG_SIZE",
                "Wrong parameter size",
            ),
            8: (
                "ERR_TIMEOUT",
                "Operation timed out",
            ),
            9: (
                "ERR_NOT_IMPLEMENTED",
                "Function has not been implemented",
            ),
        }

        for errCode, (errName, errMsg) in self.errors.items():
            setattr(self, errName, type(errName, (Exception,), {}))

    def handle(self, errorCode):
        if errorCode not in self.errors.keys():
            raise RuntimeError("Unexpected error code")

        if errorCode == 0:
            pass
        else:
            errorName, errorMessage = self.errors[errorCode]
            ERROR = getattr(self, errorName)
            raise ERROR(errorMessage)

        return errorCode


class SESWrapper:
    def __init__(
        self,
        *,
        SESWrapperDLLPath: str,
    ):
        self.SESDLL = ctypes.WinDLL(SESWrapperDLLPath)
        self.err = SESError()
        self.propertyTypes = {
            "lib_description": builtins.str,
            "lib_version": builtins.str,
            "lib_error": builtins.str,
            "lib_working_dir": builtins.str,
            "instrument_library": builtins.str,
            "instrument_status": builtins.int,
            "always_delay_region": builtins.bool,
            "allow_io_with_detector": builtins.bool,
            "instrument_model": builtins.str,
            "instrument_serial_no": builtins.str,
            "detector_info": DetectorInfo,
            "detector_region": DetectorRegion,
            "element_set_count": builtins.int,
            "element_set": builtins.str,
            "element_name_count": builtins.int,
            "element_name": builtins.str,
            "lens_mode_count": builtins.int,
            "lens_mode": builtins.str,
            "pass_energy_count": builtins.int,
            "pass_energy": builtins.float,
            "analyzer_region": AnalyserRegion,
            "use_binding_energy": builtins.bool,
            "use_external_io": builtins.bool,
            "use_detector": builtins.bool,
            "use_spin": builtins.bool,
            "region_name": builtins.str,
            "temp_file_name": builtins.str,
            "reset_data_between_iterations": builtins.bool,
        }
        self.dataParametersAcq = {
            "acq_channels": self.GetAcquiredDataInteger,
            "acq_slices": self.GetAcquiredDataInteger,
            "acq_iterations": self.GetAcquiredDataInteger,
            "acq_intensity_unit": self.GetAcquiredDataString,
            "acq_channel_unit": self.GetAcquiredDataString,
            "acq_slice_unit": self.GetAcquiredDataString,
            "acq_spectrum": self.GetAcquiredDataVectorDouble,
            "acq_image": self.GetAcquiredDataVectorDouble,
            "acq_slice": self.GetAcquiredDataVectorDouble,
            "acq_channel_scale": self.GetAcquiredDataVectorDouble,
            "acq_slice_scale": self.GetAcquiredDataVectorDouble,
            "acq_current_point": self.GetAcquiredDataInteger,
            "acq_point_intensity": self.GetAcquiredDataDouble,
            "acq_raw_image": self.GetAcquiredDataVectorInt32,
            "acq_current_step": self.GetAcquiredDataInteger,
            "acq_elapsed_time": self.GetAcquiredDataDouble,
            "acq_io_ports": self.GetAcquiredDataInteger,
            "acq_io_size": self.GetAcquiredDataInteger,
            "acq_io_iterations": self.GetAcquiredDataInteger,
            "acq_io_unit": self.GetAcquiredDataString,
            "acq_io_scale": self.GetAcquiredDataVectorDouble,
            "acq_io_spectrum": self.GetAcquiredDataVectorDouble,
            "acq_io_data": self.GetAcquiredDataVectorDouble,
            "acq_io_port_name": self.GetAcquiredDataString,
        }

    def CheckAnalyzerRegion(
        self,
        analyzerRegion: AnalyserRegion,
        steps: int,
        time_ms: float,
        energyStep: float,
    ):
        errorCode = self.SESDLL.WRP_CheckAnalyzerRegion(
            ctypes.byref(analyzerRegion),
            ctypes.byref(ctypes.c_int(steps)),
            ctypes.byref(ctypes.c_double(time_ms)),
            ctypes.byref(ctypes.c_double(energyStep)),
        )
        return self.err.handle(errorCode)

    def ContinueAcquisition(self):
        errorCode = self.SESDLL.WRP_ContinueAcquisition()
        return self.err.handle(errorCode)

    def Finalize(self):
        errorCode = self.SESDLL.WRP_Finalize()
        return self.err.handle(errorCode)

    def GetAcquiredData(
        self,
        parameter: str,
        *,
        index: int = 0,
        size: int = None,
    ):
        if parameter not in self.dataParametersAcq.keys():
            raise RuntimeError(f"Data parameter not found: {parameter}")
        errorCode = 0

        acqFunc = self.dataParametersAcq[parameter]

        if acqFunc in [
            self.GetAcquiredDataVectorDouble,
            self.GetAcquiredDataVectorInt32,
        ]:
            if size is None:
                raise ValueError(f"Size of {parameter} should be specified")
            errorCode, returnValue = acqFunc(parameter, size=size, index=index)
        else:
            errorCode, returnValue = acqFunc(parameter, index=index)

        return (
            self.err.handle(errorCode),
            returnValue,
        )

    def GetAcquiredDataDouble(
        self,
        parameter: str,
        *,
        index: int = 0,
    ):
        returnValue = ctypes.c_double(0)
        returnSize = ctypes.c_int(0)

        errorCode = self.SESDLL.WRP_GetAcquiredDataDouble(
            parameter.encode("ASCII"),
            ctypes.c_int(index),
            ctypes.byref(returnValue),
            ctypes.byref(returnSize),
        )

        return (
            self.err.handle(errorCode),
            returnValue.value,
        )

    def GetAcquiredDataInteger(
        self,
        parameter: str,
        *,
        index: int = 0,
    ):
        returnValue = ctypes.c_int(0)
        returnSize = ctypes.c_int(0)

        errorCode = self.SESDLL.WRP_GetAcquiredDataInteger(
            parameter.encode("ASCII"),
            ctypes.c_int(index),
            ctypes.byref(returnValue),
            ctypes.byref(returnSize),
        )

        return (
            self.err.handle(errorCode),
            returnValue.value,
        )

    def GetAcquiredDataString(
        self,
        parameter: str,
        *,
        index: int = 0,
    ):
        returnValue = ctypes.create_string_buffer(2000)
        returnSize = ctypes.c_int(2000)

        errorCode = self.SESDLL.WRP_GetAcquiredDataString(
            parameter.encode("ASCII"),
            ctypes.c_int(index),
            ctypes.byref(returnValue),
            ctypes.byref(returnSize),
        )

        return (
            self.err.handle(errorCode),
            returnValue.value,
        )

    def GetAcquiredDataVectorDouble(
        self,
        parameter: str,
        *,
        size: int,
        index: int = 0,
    ):
        returnValue = (ctypes.c_double * size)()
        returnSize = ctypes.c_int(size)

        errorCode = self.SESDLL.WRP_GetAcquiredDataVectorDouble(
            parameter.encode("ASCII"),
            ctypes.c_int(index),
            ctypes.byref(returnValue),
            ctypes.byref(returnSize),
        )

        return (
            self.err.handle(errorCode),
            np.array(returnValue),
        )

    def GetAcquiredDataVectorInt32(
        self,
        parameter: str,
        *,
        size: int,
        index: int = 0,
    ):
        returnValue = (ctypes.c_int * size)()
        returnSize = ctypes.c_int(size)

        errorCode = self.SESDLL.WRP_GetAcquiredDataVectorInt32(
            parameter.encode("ASCII"),
            ctypes.c_int(index),
            ctypes.byref(returnValue),
            ctypes.byref(returnSize),
        )

        return (
            self.err.handle(errorCode),
            np.array(returnValue),
        )

    def GetAnalyzerRegion(self):
        analyzerRegion = AnalyserRegion({})

        errorCode = self.SESDLL.WRP_GetAnalyzerRegion(
            ctypes.byref(analyzerRegion),
        )

        return (
            self.err.handle(errorCode),
            dict(analyzerRegion),
        )

    def GetBindingEnergy(self):
        bindingEnergy = ctypes.c_double(0)

        errorCode = self.SESDLL.WRP_GetBindingEnergy(
            ctypes.byref(bindingEnergy),
        )

        return self.err.handle(
            errorCode,
            bindingEnergy.value,
        )

    def GetDetectorInfo(self):
        detectorInfo = DetectorInfo({})

        errorCode = self.SESDLL.WRP_GetDetectorInfo(
            ctypes.byref(detectorInfo),
        )

        return (
            self.err.handle(errorCode),
            dict(detectorInfo),
        )

    def GetDetectorRegion(self):
        detectorRegion = DetectorRegion({})

        errorCode = self.SESDLL.WRP_GetDetectorRegion(
            ctypes.byref(detectorRegion),
        )

        return (
            self.err.handle(errorCode),
            dict(detectorRegion),
        )

    def GetElementVoltage(
        self,
        elementName: str,
    ):
        voltage = ctypes.c_double(0)

        errorCode = self.SESDLL.WRP_GetElementVoltage(
            elementName.encode("ASCII"),
            ctypes.byref(voltage),
        )

        return (
            self.err.handle(errorCode),
            voltage.value,
        )

    def GetExcitationEnergy(self):
        excitationEnergy = ctypes.c_double(0)

        errorCode = self.SESDLL.WRP_GetExcitationEnergy(
            ctypes.byref(excitationEnergy),
        )

        return (
            self.err.handle(errorCode),
            excitationEnergy.value,
        )

    def GetKineticEnergy(self):
        kineticEnergy = ctypes.c_double(0)

        errorCode = self.SESDLL.WRP_GetKineticEnergy(
            ctypes.byref(kineticEnergy),
        )

        return (
            self.err.handle(errorCode),
            kineticEnergy.value,
        )

    def GetProperty(
        self,
        property: str,
        index: int = 0,
    ):
        if property not in self.propertyTypes.keys():
            raise RuntimeError(f"Property not found: {property}")
        errorCode = 0

        match self.propertyTypes[property]:
            case builtins.bool:
                errorCode, returnValue = self.GetPropertyBool(property, index)
            case builtins.float:
                errorCode, returnValue = self.GetPropertyDouble(property, index)
            case builtins.int:
                errorCode, returnValue = self.GetPropertyInteger(property, index)
            case builtins.str:
                errorCode, returnValue = self.GetPropertyString(property, index)

        return (
            self.err.handle(errorCode),
            returnValue,
        )

    def GetPropertyBool(
        self,
        property: str,
        index: int = 0,
    ):
        returnValue = ctypes.c_bool(False)
        returnSize = ctypes.c_int(0)

        errorCode = self.SESDLL.WRP_GetPropertyBool(
            property.encode("ASCII"),
            ctypes.c_int(index),
            ctypes.byref(returnValue),
            ctypes.byref(returnSize),
        )

        return (
            self.err.handle(errorCode),
            returnValue.value,
        )

    def GetPropertyDouble(
        self,
        property: str,
        index: int = 0,
    ):
        returnValue = ctypes.c_double(0)
        returnSize = ctypes.c_int(0)

        errorCode = self.SESDLL.WRP_GetPropertyDouble(
            property.encode("ASCII"),
            ctypes.c_int(index),
            ctypes.byref(returnValue),
            ctypes.byref(returnSize),
        )

        return (
            self.err.handle(errorCode),
            returnValue.value,
        )

    def GetPropertyInteger(
        self,
        property: str,
        index: int = 0,
    ):
        returnValue = ctypes.c_int(0)
        returnSize = ctypes.c_int(0)

        errorCode = self.SESDLL.WRP_GetPropertyInteger(
            property.encode("ASCII"),
            ctypes.c_int(index),
            ctypes.byref(returnValue),
            ctypes.byref(returnSize),
        )

        return (
            self.err.handle(errorCode),
            returnValue.value,
        )

    def GetPropertyString(
        self,
        property: str,
        index: int = 0,
    ):
        returnValue = ctypes.create_string_buffer(2000)
        returnSize = ctypes.c_int(2000)

        errorCode = self.SESDLL.WRP_GetPropertyString(
            property.encode("ASCII"),
            ctypes.c_int(index),
            ctypes.byref(returnValue),
            ctypes.byref(returnSize),
        )

        return (
            self.err.handle(errorCode),
            returnValue.value.decode("ASCII"),
        )

    def InitAcquisition(
        self,
        blockPointReady: bool,
        blockRegionReady: bool,
    ):
        errorCode = self.SESDLL.WRP_InitAcquisition(
            ctypes.c_bool(blockPointReady),
            ctypes.c_bool(blockRegionReady),
        )
        return self.err.handle(errorCode)

    def Initialize(self):
        errorCode = self.SESDLL.WRP_Initialize(0)
        return self.err.handle(errorCode)

    def LoadInstrument(
        self,
        fileName: str,
    ):
        errorCode = self.SESDLL.WRP_LoadInstrument(
            fileName.encode("ASCII"),
        )
        return self.err.handle(errorCode)

    def LoadLensTable(
        self,
        lensmode: str,
        filePath: str,
    ):
        errorCode = self.SESDLL.WRP_LoadLensTable(
            lensmode.encode("ASCII"),
            filePath.encode("ASCII"),
        )
        return self.err.handle(errorCode)

    def OpenGUI(
        self,
        name: typing.Literal[
            "GDS_InstallInstrument",
            "GDS_InstallSupplies",
            "GDS_InstallElements",
            "GDS_InstallLensModes",
            "GDS_SetupSignals",
            "GDS_CalibrateVoltages",
            "GDS_CalibrateDetector",
            "GDS_ControlSupplies",
            "GDS_SupplyInfo",
            "GDS_DetectorInfo",
        ],
    ):
        errorCode = self.SESDLL.WRP_OpenGUI(
            name.encode("ASCII"),
        )
        return self.err.handle(errorCode)

    def ResetHW(self):
        errorCode = self.SESDLL.WRP_ResetHW()
        return self.err.handle(errorCode)

    def SaveInstrument(
        self,
        fileName: str,
    ):
        errorCode = self.SESDLL.WRP_SaveInstrument(
            fileName.encode("ASCII"),
        )
        return self.err.handle(errorCode)

    def SetAnalyzerRegion(
        self,
        analyzerRegion: AnalyserRegion,
    ):
        errorCode = self.SESDLL.WRP_SetAnalyzerRegion(
            ctypes.byref(analyzerRegion),
        )
        return self.err.handle(errorCode)

    def SetBindingEnergy(
        self,
        bindingEnergy: float,
    ):
        errorCode = self.SESDLL.WRP_SetBindingEnergy(
            ctypes.c_double(bindingEnergy),
        )
        return self.err.handle(errorCode)

    def SetDetectorRegion(
        self,
        detectorRegion: DetectorRegion,
    ):
        errorCode = self.SESDLL.WRP_SetDetectorRegion(
            ctypes.byref(detectorRegion),
        )
        return self.err.handle(errorCode)

    def SetElementVoltage(
        self,
        elementName: str,
        voltage: float,
    ):
        errorCode = self.SESDLL.WRP_SetElementVoltage(
            elementName.encode("ASCII"),
            ctypes.c_double(voltage),
        )
        return self.err.handle(errorCode)

    def SetExcitationEnergy(
        self,
        excitationEnergy: float,
    ):
        errorCode = self.SESDLL.WRP_SetExcitationEnergy(
            ctypes.c_double(excitationEnergy),
        )
        return self.err.handle(errorCode)

    def SetKineticEnergy(
        self,
        kineticEnergy: float,
    ):
        errorCode = self.SESDLL.WRP_SetKineticEnergy(
            ctypes.c_double(kineticEnergy),
        )
        return self.err.handle(errorCode)

    def SetProperty(
        self,
        property: str,
        value,
    ):

        if property not in self.propertyTypes.keys():
            raise RuntimeError(f"Property not found: {property}")
        errorCode = 0

        try:
            match self.propertyTypes[property]:
                case builtins.bool:
                    assert isinstance(value, bool)
                    errorCode = self.SetPropertyBool(property, value)
                case builtins.float:
                    assert isinstance(value, float)
                    errorCode = self.SetPropertyDouble(property, value)
                case builtins.int:
                    assert isinstance(value, int)
                    errorCode = self.SetPropertyInteger(property, value)
                case builtins.str:
                    assert isinstance(value, str)
                    errorCode = self.SetPropertyString(property, value)
        except AssertionError:
            raise TypeError(
                "Expected value of type {} but got {}".format(
                    self.propertyTypes[property].__name__,
                    type(value).__name__,
                )
            )
        except Exception as e:
            raise e
        else:
            return self.err.handle(errorCode)

    def SetPropertyBool(
        self,
        property: str,
        value: bool,
    ):
        errorCode = self.SESDLL.WRP_SetPropertyBool(
            property.encode("ASCII"),
            -1,
            ctypes.byref(ctypes.c_bool(value)),
        )
        return self.err.handle(errorCode)

    def SetPropertyDouble(
        self,
        property: str,
        value: float,
    ):
        errorCode = self.SESDLL.WRP_SetPropertyDouble(
            property.encode("ASCII"),
            -1,
            ctypes.byref(ctypes.c_double(value)),
        )
        return self.err.handle(errorCode)

    def SetPropertyInteger(
        self,
        property: str,
        value: int,
    ):
        errorCode = self.SESDLL.WRP_SetPropertyInteger(
            property.encode("ASCII"),
            -1,
            ctypes.byref(ctypes.c_int(value)),
        )
        return self.err.handle(errorCode)

    def SetPropertyString(
        self,
        property: str,
        value: str,
    ):
        errorCode = self.SESDLL.WRP_SetPropertyString(
            property.encode("ASCII"),
            0,
            value.encode("ASCII"),
        )
        return self.err.handle(errorCode)

    def SetupDetector(
        self,
        detectorRegion: DetectorRegion,
    ):
        errorCode = self.SESDLL.WRP_SetupDetector(
            ctypes.byref(detectorRegion),
        )
        return self.err.handle(errorCode)

    def StartAcquisition(self):
        errorCode = self.SESDLL.WRP_StartAcquisition()
        return self.err.handle(errorCode)

    def StopAcquisition(self):
        errorCode = self.SESDLL.WRP_StopAcquisition()
        return self.err.handle(errorCode)

    def TestHW(self):
        errorCode = self.SESDLL.WRP_TestHW()
        return self.err.handle(errorCode)

    def Validate(
        self,
        elementSet: str,
        lensMode: str,
        passEnergy: float,
        kineticEnergy: float,
    ):
        errorCode = self.SESDLL.WRP_Validate(
            elementSet.encode("ASCII"),
            lensMode.encode("ASCII"),
            ctypes.c_double(passEnergy),
            ctypes.c_double(kineticEnergy),
        )
        return self.err.handle(errorCode)

    def WaitForPointReady(
        self,
        timeout_ms: int,
    ):
        errorCode = self.SESDLL.WRP_WaitForPointReady(
            ctypes.c_int(timeout_ms),
        )
        return self.err.handle(errorCode)

    def WaitForRegionReady(
        self,
        timeout_ms: int,
    ):
        errorCode = self.SESDLL.WRP_WaitForRegionReady(
            ctypes.c_int(timeout_ms),
        )
        return self.err.handle(errorCode)

    def ZeroSupplies(self):
        errorCode = self.SESDLL.WRP_ZeroSupplies()
        return self.err.handle(errorCode)
