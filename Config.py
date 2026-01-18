import os

SESWrapperDLLPath = os.path.join(
    "D:" + os.sep,
    "SESWrapper",
    "seswrapper_2.7.7_win64",
    "seswrapper_2.7.7_Win64",
    "SESWrapper.dll",
)
SESDirPath = os.path.join(
    "D:" + os.sep,
    "SES_1.9.2_Win64",
)
SESInstrumentDLLPath = os.path.join(
    SESDirPath,
    "dll",
    "SESInstrument.dll",
)
SESInstrumentParametersPath = os.path.join(
    SESDirPath,
    "data",
    "00000.dat",
)
DeflectorEnabled = False
LuaDLLPath = os.path.join(
    SESDirPath,
    "dll",
    "Lua",
    "lua5.2.dll",
)  # Only required for deflector control.
DA30DLLPath = os.path.join(
    SESDirPath,
    "dll",
    "DA30",
    "s_series.dll",
)  # Only required for deflector control.
LensTableDirPath = os.path.join(
    SESDirPath,
    "data",
    "lenstables",
)  # Only required for deflector control.
NetworkViewerAddress = "tcp://127.0.0.1:55555"
FrameSize = (970, 1064)
AnalyserElementSet = "SubmeV"

DataStorageDirPath = os.path.join(
    "D:" + os.sep,
    "DATA",
    "TEST",
)
