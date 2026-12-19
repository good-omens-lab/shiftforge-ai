
from factory_energy import calculate_energy_cost

# Test JOB-02:
# 10 kW machine, 90 minutes, starting at minute 0

energy, cost = calculate_energy_cost(
    start=0,
    duration=90,
    power_kw=10
)

print("Energy:", energy, "kWh")
print("Electricity cost: Rs.", cost)
