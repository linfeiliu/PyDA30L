# PyDA30L
This is a compact Python wrapper for the Scienta Omicron spectrometer software SES.

This software provides access to **deflection angle control** for DA30-L analysers.

This software has been tested with SESWrapper 2.7.7 and SES 1.9.2.

## Repository overview
* `AnalyserUtilities.py` High-level utilities for analyser control.
* `CameraUtilities.py` High-level utilities for interacting with the raw detector camera.
* `Config.py` Centralized configuration for paths and environment settings.
* `DA30Utilities.py` Low-level classes for constructing lens tables with deflection angles for DA30-L analysers.
* `Demo.ipynb` Demonstration Jupyter notebook showcasing basic usage.
* `IOUtilities.py` Example classes for data input/output and file handling.
* `requirements.txt` List of Python dependencies required to run the wrapper.
* `SessionControl.py` Example high-level utilities for experiment session control and sequential execution of predefined operations.
* `SESUtilities.py` Low-level Python interface to Scienta Omicron’s `SESWrapper.dll`.