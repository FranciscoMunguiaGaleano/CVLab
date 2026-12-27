# Toledo pH meter bridge

On the Linux acquisition host install `python -m pip install -r requirements.txt` with CVLabCore alongside this folder. Verify the evdev input device and read permissions. Start `python phmetterAPI.py` on the instrument host. GET /status and /read_ph on port 5005 expose acquisition state and the most recent reading. Check pH and temperature together. The auxiliary button actuator is a separate TCP device. The dummy HTTP service uses port 5013.

[CVLab platform video](https://youtu.be/3tm7NqCpE-c)
