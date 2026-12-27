import matplotlib.pyplot as plt
import csv
from io import StringIO
import requests

# -----------------------------------
# Config
# -----------------------------------
BASE_URL = "http://192.168.0.142:8080/api/v1/potentiostat"

potentiostats = {
    "potentiostat_1": 1,
    "potentiostat_2": 2,
    "potentiostat_3": 3
}

p_id = potentiostats["potentiostat_1"]

# -----------------------------------
# Payload (sent as QUERY params to match backend driver)
# -----------------------------------
payload = {
    "i_range": 5,
    "start_potential": 0,
    "potential_vertex": 1,
    "scan_rate": 100,
    "cycles": 1,
    "increment": 0.01
}

# -----------------------------------
# Call Flask endpoint directly
# IMPORTANT: use params= (NOT json=)
# -----------------------------------
url = f"{BASE_URL}/{p_id}/cyclic_voltammetry"

response = requests.post(
    url,
    params=payload,
    timeout=None  # important for long experiments
)

# -----------------------------------
# Error handling
# -----------------------------------
if not response.ok:
    raise RuntimeError(
        f"Request failed: {response.status_code} - {response.text}"
    )

csv_bytes = response.content

# -----------------------------------
# Parse CSV
# -----------------------------------
csv_text = csv_bytes.decode("utf-8")
csv_data = StringIO(csv_text)
reader = csv.DictReader(csv_data)

potential = []
current = []

for row in reader:
    potential.append(float(row["Potential"]))
    current.append(float(row["Current"]))

# -----------------------------------
# Plot
# -----------------------------------
plt.figure()
plt.plot(potential, current)
plt.xlabel("Potential (V)")
plt.ylabel("Current (A)")
plt.title(f"Cyclic Voltammetry (P{p_id})")
plt.grid()

plt.show()