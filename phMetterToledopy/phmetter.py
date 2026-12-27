from evdev import InputDevice
import json
import re
from datetime import datetime

path = '/dev/input/by-id/usb-METTLER_TOLEDO_FiveEasy_Plus_pH_mV_30239158_SerHID-event-if00'
device = InputDevice(path)

print("Listening for Mettler Toledo data...")

buffer = ""

for event in device.read_loop():
    if event.type == 3 and event.code == 40:
        val = event.value
        
        if 0 <= val <= 127:
            char = chr(val)

            if char == '\r':  # End of line
                line = buffer.strip()
                if line:
                    print(f"Received: {line}")

                    # 👉 Extract pH + temperature from ME line
                    if line.startswith("ME"):
                        match = re.search(r"ME\s+([\d\.]+)\s+pH\s+([\d\.]+)\s+C", line)
                        if match:
                            ph = float(match.group(1))
                            temp = float(match.group(2))

                            data = {
                                "timestamp": datetime.now().isoformat(),
                                "pH": ph,
                                "temperature_C": temp
                            }

                            # Save to JSON file
                            with open("ph_data.json", "a") as f:
                                f.write(json.dumps(data) + "\n")

                            print(f"Saved: {data}")

                buffer = ""

            elif char != '\n':
                buffer += char
