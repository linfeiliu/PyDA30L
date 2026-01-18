import ctypes
import os
import typing
import math
import configparser


class LuaWrapper:
    """
    This is a basic Lua wrapper for creating lens tables for Scienta Omicron DA30 electron analysers.
    """

    def __init__(
        self,
        *,
        LuaDLLPath: str,
    ):
        self.luaDLL = ctypes.CDLL(LuaDLLPath)

        # Define parameter types and return type of functions.
        self.__defineFunctions()

        # Initialize Lua state.
        self.luaState = self.luaDLL.luaL_newstate()
        if not self.luaState:
            raise RuntimeError("Failed to initialize Lua state.")
        self.luaDLL.luaL_openlibs(self.luaState)

    def __defineFunctions(self):
        self.luaDLL.luaL_newstate.argtypes = []
        self.luaDLL.luaL_newstate.restype = ctypes.POINTER(ctypes.c_void_p)

        self.luaDLL.luaL_openlibs.argtypes = [
            ctypes.POINTER(ctypes.c_void_p),
        ]
        self.luaDLL.luaL_openlibs.restype = None

        self.luaDLL.lua_getglobal.argtypes = [
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_char_p,
        ]
        self.luaDLL.lua_getglobal.restype = None

        self.luaDLL.lua_getfield.argtypes = [
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_int,
            ctypes.c_char_p,
        ]
        self.luaDLL.lua_getfield.restype = None

        self.luaDLL.lua_pushstring.argtypes = [
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_char_p,
        ]
        self.luaDLL.lua_pushstring.restype = None

        self.luaDLL.lua_pushnumber.argtypes = [
            ctypes.c_void_p,
            ctypes.c_double,
        ]
        self.luaDLL.lua_pushnumber.restype = None

        self.luaDLL.lua_pcallk.argtypes = [
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
        ]
        self.luaDLL.lua_pcallk.restype = ctypes.c_int

        self.luaDLL.lua_setglobal.argtypes = [
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_char_p,
        ]
        self.luaDLL.lua_setglobal.restype = None

        self.luaDLL.lua_setfield.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_char_p,
        ]
        self.luaDLL.lua_setfield.restype = None

        self.luaDLL.luaL_loadstring.argtypes = [
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_char_p,
        ]
        self.luaDLL.luaL_loadstring.restype = ctypes.c_int

        self.luaDLL.lua_tonumberx.argtypes = [
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_int),
        ]
        self.luaDLL.lua_tonumberx.restype = ctypes.c_double

        self.luaDLL.lua_tointegerx.argtypes = [
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_int),
        ]
        self.luaDLL.lua_tointegerx.restype = ctypes.c_int

        self.luaDLL.lua_tolstring.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_size_t),
        ]
        self.luaDLL.lua_tolstring.restype = ctypes.c_char_p

        self.luaDLL.lua_settop.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int,
        ]
        self.luaDLL.lua_settop.restype = None

    def getGlobal(
        self,
        varName: str,
    ):
        self.luaDLL.lua_getglobal(
            self.luaState,
            varName.encode("ASCII"),
        )

    def getField(
        self,
        field: str,
    ):
        self.luaDLL.lua_getfield(
            self.luaState,
            -1,
            field.encode("ASCII"),
        )

    def pushString(
        self,
        value: str,
    ):
        self.luaDLL.lua_pushstring(
            self.luaState,
            value.encode("ASCII"),
        )

    def pushNumber(
        self,
        value: float,
    ):
        self.luaDLL.lua_pushnumber(
            self.luaState,
            value,
        )

    def call(
        self,
        nArgs: int,
        nResults: int,
    ):
        errorCode = self.luaDLL.lua_pcallk(
            self.luaState,
            nArgs,
            nResults,
            0,  # Message handler.
        )

        if errorCode != 0:
            raise RuntimeError(
                f"Error [{errorCode}] encountered while executing lua commands."
            )

        return errorCode

    def setGlobal(
        self,
        varName: str,
    ):
        self.luaDLL.lua_setglobal(
            self.luaState,
            varName.encode("ASCII"),
        )

    def setField(
        self,
        fieldName: str,
        *,
        index: int = -1,
    ):
        self.luaDLL.lua_setfield(
            self.luaState,
            index,
            fieldName.encode("ASCII"),
        )

    def doString(
        self,
        commands: str,
    ):
        self.luaDLL.luaL_loadstring(self.luaState, commands.encode("ASCII"))
        self.call(0, 0)

    def require(
        self,
        module: str,
    ):
        self.getGlobal("require")
        self.pushString(module)
        self.call(1, 1)

    def getOutput(
        self,
        dataType: typing.Type[typing.Union[float, int, str]],
        index: int,
    ):
        value = None
        if dataType == float:
            value = self.luaDLL.lua_tonumberx(
                self.luaState,
                index,
                ctypes.byref(ctypes.c_int(0)),
            )
        elif dataType == int:
            value = self.luaDLL.lua_tointegerx(
                self.luaState,
                index,
                ctypes.byref(ctypes.c_int(0)),
            )
        elif dataType == str:
            value = self.luaDLL.lua_tolstring(
                self.luaState,
                -1,
                None,
            ).decode("ASCII")
        return value

    def addPath(
        self,
        path: str,
    ):
        self.getGlobal("package")
        self.getField("cpath")
        oldPath = self.getOutput(str, -1)
        newPath = f"{oldPath};{path + os.sep}?.dll"
        self.pushString(newPath)
        self.setField("cpath", index=-3)

    def setStackTop(
        self,
        index: int,
    ):
        self.luaDLL.lua_settop(
            self.luaState,
            ctypes.c_int(index),
        )


class DA30Wrapper:
    def __init__(
        self,
        *,
        LuaDLLPath: str,
        DA30DLLPath: str,
        LensTableDirPath: str,
    ):
        self.LuaDLLPath = LuaDLLPath
        self.DA30DLLPath = DA30DLLPath
        self.LensTableDirPath = LensTableDirPath
        self.lua = LuaWrapper(LuaDLLPath=self.LuaDLLPath)
        self.__initializeLua()

    def __initializeLua(self):
        self.lua.addPath(os.path.dirname(self.DA30DLLPath)),
        self.lua.require("s_series")
        self.lua.setGlobal("DA30dll")

    def __setInputString(
        self,
        parameter: str,
        value: str,
    ):
        self.lua.getGlobal("DA30dll")
        self.lua.getField("setInputString")
        self.lua.pushString(parameter)
        self.lua.pushString(value)
        self.lua.call(2, 1)

    def __ioInitialize(self):
        self.lua.getGlobal("DA30dll")
        self.lua.getField("ioInitialize")
        self.lua.call(0, 0)

    def __setInputNumber(
        self,
        parameter: str,
        value: float,
    ):
        self.lua.getGlobal("DA30dll")
        self.lua.getField("setInputNumber")
        self.lua.pushString(parameter)
        self.lua.pushNumber(value)
        self.lua.call(2, 0)

    def __getOutputNumber(
        self,
        parameter: str,
    ):
        self.lua.getGlobal("DA30dll")
        self.lua.getField("getOutputNumber")
        self.lua.pushString(parameter)
        self.lua.call(1, 2)
        value = self.lua.getOutput(float, -2)
        errorCode = self.lua.getOutput(int, -1)

        return (
            value,
            errorCode,
        )

    def __getInputNumber(
        self,
        parameter: str,
    ):
        self.lua.getGlobal("DA30dll")
        self.lua.getField("getInputNumber")
        self.lua.pushString(parameter)
        self.lua.call(1, 2)
        value = self.lua.getOutput(float, -2)
        errorCode = self.lua.getOutput(int, -1)

        return (
            value,
            errorCode,
        )

    def __verifyLensMode(
        self,
        lensMode: str,
    ):
        return os.path.exists(f"{self.LensTableDirPath}{os.sep}{lensMode}.ini")

    def __setLensMode(
        self,
        lensMode: str,
    ):
        self.__setInputString(
            "iniFile",
            f"{self.LensTableDirPath}{os.sep}{lensMode}.ini",
        )
        errorCode = self.lua.getOutput(int, -1)

        if errorCode == 0:
            self.__setInputString(
                "tableName",
                "<tablename>",
            )
            self.__ioInitialize()

    def __addEnergy(
        self,
        file: typing.TextIO,
        kineticEnergy: float,
    ):
        self.__setInputNumber("Ek", kineticEnergy)
        L1, _ = self.__getOutputNumber("L1")
        L2, _ = self.__getOutputNumber("L2")
        L3, _ = self.__getOutputNumber("L3")
        L4, _ = self.__getOutputNumber("L4")
        Left1, _ = self.__getOutputNumber("Left1")
        Right1, _ = self.__getOutputNumber("Right1")
        Up1, _ = self.__getOutputNumber("Up1")
        Down1, _ = self.__getOutputNumber("Down1")
        Left2, _ = self.__getOutputNumber("Left2")
        Right2, _ = self.__getOutputNumber("Right2")
        Up2, _ = self.__getOutputNumber("Up2")
        Down2, _ = self.__getOutputNumber("Down2")
        EpLocal, _ = self.__getInputNumber("Ep")
        EOffsetLocal = EpLocal - 1
        EkWithShift = kineticEnergy - EOffsetLocal

        values = [
            EkWithShift,
            L1,
            L2,
            L3,
            L4,
            Left1,
            Right1,
            Up1,
            Down1,
            Left2,
            Right2,
            Up2,
            Down2,
        ]
        formattedString = "\t".join([f"{val:.14g}" for val in values]) + "\n"
        file.write(formattedString)

    def __parseIniFile(
        self,
        filePath: str,
    ):
        config = configparser.RawConfigParser()
        config.optionxform = str
        config.read(filePath)

        calibrationPointCount = int(
            config[r"s_header\<tablename>"]["calibrationPointCount"]
        )

        DA30AngularRange = (
            float(
                config[rf"calibrationPoint\<tablename>\{calibrationPointCount - 1}"][
                    "thetaKnotVector"
                ]
                .strip()
                .split()[-1]
            )
            / math.pi
            * 180
        )  # [deg]

        EkEpList = [
            float(config[rf"calibrationPoint\<tablename>\{index}"]["Ek"])
            for index in range(calibrationPointCount)
        ]

        return (
            calibrationPointCount,
            DA30AngularRange,
            EkEpList,
        )

    def createLensTable(
        self,
        *,
        lensMode: str,
        filePath: str,
        thetaX: float,  # [deg], parallel to analyser entrance slit.
        thetaY: float,  # [deg], perpendicular to analyser entrance slit.
        passEnergy: float = 1.0,
    ):
        if self.__verifyLensMode(lensMode):
            self.__setLensMode(lensMode)

        (
            calibrationPointCount,
            DA30AngularRange,
            energyList,
        ) = self.__parseIniFile(f"{self.LensTableDirPath}{os.sep}{lensMode}.ini")

        if len(energyList) == 0:
            return

        thetaX = min(thetaX, DA30AngularRange) / 180 * math.pi
        thetaY = min(thetaY, DA30AngularRange) / 180 * math.pi

        self.__setInputNumber("Ep", passEnergy)
        self.__setInputNumber("thetaX", thetaX)
        self.__setInputNumber("thetaY", thetaY)

        file = open(filePath, "w")
        file.write(
            "\t".join(
                [
                    "Ek",
                    "L1",
                    "L2",
                    "L3",
                    "L4",
                    "Left1",
                    "Right1",
                    "Up1",
                    "Down1",
                    "Left2",
                    "Right2",
                    "Up2",
                    "Down2",
                    "\n\n",
                ]
            )
        )

        offset = 0
        first = False
        last = False

        for index in range(calibrationPointCount):
            if energyList[index] / passEnergy + offset < energyList[0]:
                if not first:
                    self.__addEnergy(file, energyList[0] * passEnergy + offset)
                    first = True
            elif energyList[index] / passEnergy + offset > energyList[-1]:
                if not last:
                    self.__addEnergy(file, energyList[-1] * passEnergy + offset)
                    last = True
            else:
                self.__addEnergy(file, energyList[index] * passEnergy)

        file.close()
        self.lua.setStackTop(0)  # Reset Lua stack.

        return (
            thetaX / math.pi * 180,
            thetaY / math.pi * 180,
        )  # Return real deflection angles.
