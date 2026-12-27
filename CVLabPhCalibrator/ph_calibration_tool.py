import socket
import json
import numpy as np
from pathlib import Path

# === Configuration ===
HOST = "192.168.0.155"
PORT = 5000
CONFIG_FILE = Path("ph_calibration.json")

# === Helper to read from Arduino ===
def read_raw_adc(host=HOST, port=PORT):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((host, port))
        s.sendall(b"1\n")
        data = s.recv(1024).decode().strip()
        try:
            return int(data)
        except ValueError:
            print("⚠️ Invalid data received:", data)
            return None

# === Convert ADC to Voltage ===
def adc_to_voltage(adc):
    return adc * (5.0 / 1023.0)

# === Main Calibration Routine ===
def calibrate_sensor():
    print("🧪 pH Sensor Calibration Tool 🧪")
    ready = input("Ready to calibrate? (y/n): ").strip().lower()
    if ready != "y":
        print("Calibration cancelled.")
        return

    readings = []
    while True:
        try:
            ph_std = float(input("\nEnter the known pH standard value (e.g., 4.0, 7.0, 10.0): "))
        except ValueError:
            print("Invalid input, please enter a numeric pH value.")
            continue

        input("Place the sensor in the pH {:.2f} solution and press Enter when ready...".format(ph_std))
        adc = read_raw_adc()
        if adc is None:
            print("⚠️ Could not read from sensor. Try again.")
            continue

        voltage = adc_to_voltage(adc)
        print(f"📈 Reading: ADC={adc}, Voltage={voltage:.3f} V")

        readings.append((ph_std, voltage))

        if len(readings) < 2:
            print("ℹ️ You need at least two calibration points.")
        else:
            done = input("Is this your last standard? (y/n): ").strip().lower()
            if done == "y":
                break

    # === Compute calibration (linear regression) ===
    ph_values = np.array([p for p, _ in readings])
    volt_values = np.array([v for _, v in readings])

    m, b = np.polyfit(volt_values, ph_values, 1)
    print("\n✅ Calibration complete!")
    print(f"Slope (m): {m:.4f}")
    print(f"Intercept (b): {b:.4f}")
    print("Equation: pH = m * Voltage + b")

    # === Save calibration to JSON ===
    data = {
        "slope": m,
        "intercept": b,
        "points": [{"pH": p, "voltage": v} for p, v in readings]
    }
    CONFIG_FILE.write_text(json.dumps(data, indent=4))
    print(f"\n💾 Calibration saved to {CONFIG_FILE.resolve()}")

# === Load calibration and test reading ===
def load_and_test():
    if not CONFIG_FILE.exists():
        print("⚠️ No calibration file found. Run calibration first.")
        return

    with open(CONFIG_FILE, "r") as f:
        data = json.load(f)

    m = data["slope"]
    b = data["intercept"]
    print(f"Loaded calibration: pH = {m:.4f} * V + {b:.4f}")

    adc = read_raw_adc()
    if adc is None:
        print("⚠️ Could not read from sensor.")
        return

    voltage = adc_to_voltage(adc)
    ph = m * voltage + b
    print(f"\n📊 Current reading -> Voltage: {voltage:.3f} V, pH: {ph:.2f}")

# === Main Menu ===
if __name__ == "__main__":
    while True:
        print("\n=== pH Sensor Menu ===")
        print("1. Calibrate sensor")
        print("2. Test calibrated reading")
        print("3. Exit")

        choice = input("Select an option: ").strip()
        if choice == "1":
            calibrate_sensor()
        elif choice == "2":
            load_and_test()
        elif choice == "3":
            print("Goodbye! 👋")
            break
        else:
            print("Invalid choice. Try again.")
