import socket
import json
from pathlib import Path

# === Configuration ===
HOST = "192.168.0.155"
PORT = 5000
CONFIG_FILE = Path("ph_calibration.json")

# === Default calibration (used if no file exists) ===
DEFAULT_SLOPE = -5.7
DEFAULT_INTERCEPT = 21.34

# === Function to read raw ADC from Arduino ===
def read_ph_raw(host=HOST, port=PORT):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((host, port))
        s.sendall(b"1\n")
        data = s.recv(1024).decode().strip()
        print(f"Raw ADC reading: {data}")
        return int(data)

# === Convert ADC to voltage ===
def adc_to_voltage(adc):
    return adc * (5.0 / 1023.0)

# === Load calibration coefficients ===
def load_calibration():
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r") as f:
                cfg = json.load(f)
                m = cfg.get("slope", DEFAULT_SLOPE)
                b = cfg.get("intercept", DEFAULT_INTERCEPT)
                print(f"Loaded calibration: pH = {m:.4f} * V + {b:.4f}")
                return m, b
        except Exception as e:
            print(f"⚠️ Error reading calibration file: {e}")
    print(f"⚠️ No calibration file found! Using defaults: "
          f"slope={DEFAULT_SLOPE}, intercept={DEFAULT_INTERCEPT}")
    return DEFAULT_SLOPE, DEFAULT_INTERCEPT

# === Main script ===
if __name__ == "__main__":
    adc_value = read_ph_raw(HOST)
    voltage = adc_to_voltage(adc_value)
    print(f"Voltage: {voltage:.3f} V")

    slope, intercept = load_calibration()
    ph = slope * voltage + intercept
    print(f"Calculated pH: {ph:.2f}")
