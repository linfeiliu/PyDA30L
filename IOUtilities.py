import Config
from datetime import datetime
import os
import h5py
import numpy as np


def saveSESSpectrumToFile(
    acquiredData: dict,
    DataStorageDirPath: str = Config.DataStorageDirPath,
    fileName: str = None,
    compression: str = "gzip",
    compressionLevel: int = 9,
):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if fileName:
        filePath = os.path.join(DataStorageDirPath, fileName)
    else:
        filePath = os.path.join(
            DataStorageDirPath,
            f"data_{timestamp}.h5",
        )
    with h5py.File(filePath, "w") as file:
        file.create_dataset(
            "Version",
            data="0.0.1",
            dtype=h5py.string_dtype(),
        )
        file.create_dataset(
            "Location",
            data="LOC",
            dtype=h5py.string_dtype(),
        )

        spectrumData = file.create_group("Spectrum")
        spectrumData.create_dataset(
            "Angles",
            data=acquiredData["angles"],
            compression=compression,
            compression_opts=compressionLevel,
        )
        spectrumData.create_dataset(
            "Energies",
            data=acquiredData["energies"],
            compression=compression,
            compression_opts=compressionLevel,
        )
        spectrumData.create_dataset(
            "Counts",
            data=acquiredData["counts"],
            compression=compression,
            compression_opts=compressionLevel,
        )

        spectrumData.create_dataset(
            "Lens Mode",
            data=acquiredData["lensMode"],
            dtype=h5py.string_dtype(),
        )
        spectrumData.create_dataset(
            "Pass Energy",
            data=acquiredData["passEnergy"],
        )
        spectrumData.create_dataset(
            "Acquisition Mode",
            data=acquiredData["acquisitionMode"],
            dtype=h5py.string_dtype(),
        )
        spectrumData.create_dataset(
            "Dwell Time",
            data=acquiredData["dwellTime"],
        )
        spectrumData.create_dataset(
            "Centre Energy",
            data=acquiredData["centreEnergy"],
        )
        spectrumData.create_dataset(
            "Method",
            data="SES",
            dtype=h5py.string_dtype(),
        )

        analyser = file.create_group("Analyser")
        if "deflectionAngles" in acquiredData:
            analyser.create_dataset(
                "Deflection Theta X",
                data=acquiredData["deflectionAngles"][0],
            )
            analyser.create_dataset(
                "Deflection Theta Y",
                data=acquiredData["deflectionAngles"][1],
            )

        file.create_dataset(
            "Start Time",
            data=acquiredData["startTime"],
            dtype=h5py.string_dtype(),
        )
        file.create_dataset(
            "End Time",
            data=acquiredData["endTime"],
            dtype=h5py.string_dtype(),
        )


def saveCameraSpectrumToFile(
    acquiredData: dict,
    DataStorageDirPath: str = Config.DataStorageDirPath,
    fileName: str = None,
    compression: str = "gzip",
    compressionLevel: int = 9,
):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if fileName:
        filePath = os.path.join(DataStorageDirPath, fileName)
    else:
        filePath = os.path.join(
            DataStorageDirPath,
            f"data_{timestamp}.h5",
        )
    with h5py.File(filePath, "w") as file:
        file.create_dataset(
            "Version",
            data="0.0.1",
            dtype=h5py.string_dtype(),
        )
        file.create_dataset(
            "Location",
            data="LOC",
            dtype=h5py.string_dtype(),
        )
        spectrumData = file.create_group("Spectrum")
        spectrumData.create_dataset(
            "Angles",
            data=acquiredData["angles"],
            compression=compression,
            compression_opts=compressionLevel,
        )
        spectrumData.create_dataset(
            "Energies",
            data=acquiredData["energies"],
            compression=compression,
            compression_opts=compressionLevel,
        )
        spectrumData.create_dataset(
            "Counts",
            data=acquiredData["counts"],
            compression=compression,
            compression_opts=compressionLevel,
        )
        spectrumData.create_dataset(
            "Lens Mode",
            data=acquiredData["lensMode"],
            dtype=h5py.string_dtype(),
        )
        spectrumData.create_dataset(
            "Pass Energy",
            data=acquiredData["passEnergy"],
        )
        spectrumData.create_dataset(
            "Acquisition Mode",
            data=acquiredData["acquisitionMode"],
            dtype=h5py.string_dtype(),
        )
        spectrumData.create_dataset(
            "Dwell Time",
            data=acquiredData["dwellTime"],
        )
        spectrumData.create_dataset(
            "Frame Count",
            data=acquiredData["nFrames"],
        )
        spectrumData.create_dataset(
            "Centre Energy",
            data=acquiredData["centreEnergy"],
        )
        spectrumData.create_dataset(
            "Method",
            data="Raw Camera",
            dtype=h5py.string_dtype(),
        )
        
        analyser = file.create_group("Analyser")
        if "deflectionAngles" in acquiredData:
            analyser.create_dataset(
                "Deflection Theta X",
                data=acquiredData["deflectionAngles"][0],
            )
            analyser.create_dataset(
                "Deflection Theta Y",
                data=acquiredData["deflectionAngles"][1],
            )

        file.create_dataset(
            "Start Time",
            data=acquiredData["startTime"],
            dtype=h5py.string_dtype(),
        )
        file.create_dataset(
            "End Time",
            data=acquiredData["endTime"],
            dtype=h5py.string_dtype(),
        )
