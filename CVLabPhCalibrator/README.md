# Analogue pH calibration

Install with `python -m pip install -r requirements.txt`. Check the probe host and port in ph_calibration_tool.py. Run `python ph_calibration_tool.py` from this directory for the interactive calibration and test functions. The utility converts ADC readings to voltage and derives calibration parameters. Preserve the previous ph_calibration.json before recalibration. The UI uses a separate copy in backend/data/calibration. Review and validate a calibration before deploying it.

[CVLab platform video](https://youtu.be/3tm7NqCpE-c)
