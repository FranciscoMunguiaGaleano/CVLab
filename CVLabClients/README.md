# CVLab server diagnostics

[Platform video](https://youtu.be/3tm7NqCpE-c)

These standalone Python clients test the Raspberry Pi services and Wi-Fi controllers independently of the React UI. From this directory install `python -m pip install -r requirements.txt`.

| Script | Purpose |
| --- | --- |
| robot_client.py | GRBL requests |
| camera_client.py | Capture and image transfer |
| dispensers_client.py and syringe_pump_client.py | Dosing and pump requests |
| ph_metter_client.py | Probe communication |
| arduinowifi_client.py and plc_client.py | TCP controller diagnostics |
| shutingdown_client.py | Host power management |

Inspect the destination, commands and output paths before invoking a script with Python. Some scripts issue commands immediately and some change equipment or host state. The backend simulation flag does not affect these scripts. Use a matching dummy endpoint for isolated checks and keep physical tests supervised.
