import requests
import matplotlib.pyplot as plt
import csv
from io import StringIO

potentiostats = {"potentiostat_1":0,
                 "potentiostat_2":1,
                 "potentiostat_3":2}

url = f"http://192.168.0.143:8000/{potentiostats["potentiostat_1"]}/cyclic_voltemmetry"

params = {
    "i_range": 5,
    "start_potential": 0,
    "potential_vertex": 1,
    "scan_rate": 100,
    "cycles": 1,
    "increment": 0.01
}

response = requests.post(url, params=params)

print(response.status_code)
#print(response.text)

csv_data = StringIO(response.text)
reader = csv.DictReader(csv_data)

potential = []
current = []

for row in reader:
    potential.append(float(row["Potential"]))
    current.append(float(row["Current"]))

# Plot
plt.figure()
plt.plot(potential, current)
plt.xlabel("Potential (V)")
plt.ylabel("Current (A)")
plt.title("Cyclic Voltammetry")
plt.grid()

plt.show()