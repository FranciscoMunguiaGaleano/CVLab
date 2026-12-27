from flask import Flask, jsonify
from evdev import InputDevice
import threading
import re
from datetime import datetime
import logging
import socket
from typing import Any, Dict, Optional
import time

logger = logging.getLogger(__name__)

app = Flask(__name__)

# Shared state (latest reading)
latest_reading = None
lock = threading.Lock()

# Device path
DEVICE_PATH = '/dev/input/by-id/usb-METTLER_TOLEDO_FiveEasy_Plus_pH_mV_30239158_SerHID-event-if00'

def read_device():
    global latest_reading

    while True:
        try:
            device = InputDevice(DEVICE_PATH)
            buffer = ""
            print("Listening for Mettler Toledo data...")

            for event in device.read_loop():
                if event.type == 3 and event.code == 40:
                    val = event.value

                    if 0 <= val <= 127:
                        char = chr(val)

                        if char == '\r':
                            line = buffer.strip()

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

                                    #with lock:
                                    latest_reading = data
                                    print(data)

                            buffer = ""
                    

                        elif char != '\n':
                            buffer += char
                    #print(latest_reading)

        except Exception as e:
            print(f"[Error] Device disconnected or unavailable: {e}")
            time.sleep(5)


# 🚀 Start background thread
threading.Thread(target=read_device, daemon=True).start()


# --- API ENDPOINTS ---

@app.route("/read_ph", methods=["GET"])
def read_ph():
    #print(latest_reading)
    #with lock:
    if latest_reading is None:
        return jsonify({"pH": "[Warning] No data available yet"}), 503

    return jsonify(latest_reading), 200
    
@app.route("/status", methods=["GET"])
def status():
    #print(latest_reading)
    #with lock:
    if latest_reading is None:
        return jsonify({"status": "waiting_for_device"}), 200
    return jsonify({"status": "ok"}), 200


# 🏁 Run server
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5005)