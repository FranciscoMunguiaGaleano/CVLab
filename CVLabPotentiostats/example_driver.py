import matplotlib.pyplot as plt
import csv
from io import StringIO
from cvlab.devices import PotentiostatClient  # <-- your driver file

# -----------------------------------
# Setup client
# -----------------------------------
pstat = PotentiostatClient(
    name="Test Potentiostat",
    base_url="http://192.168.0.143:8000"
)

# Map (same idea as yours)
potentiostats = {
    "potentiostat_1": 0,
    "potentiostat_2": 1,
    "potentiostat_3": 2
}

p_id = potentiostats["potentiostat_1"]

# -----------------------------------
# Run experiment (Cyclic Voltammetry)
# -----------------------------------
csv_bytes = pstat.cyclic_voltammetry(
    potentiostat_id=p_id,
    i_range=5,
    start_potential=0,
    potential_vertex=1,
    scan_rate=100,
    cycles=1,
    increment=0.01
)

if csv_bytes is None:
    raise RuntimeError("Experiment failed")

# -----------------------------------
# Convert CSV → readable text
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