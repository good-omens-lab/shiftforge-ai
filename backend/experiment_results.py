EXPERIMENTS = [
    {
        "max_makespan": 180,
        "actual_makespan": 180,
        "energy": 85.00,
        "cost": 716.00
    },
    {
        "max_makespan": 190,
        "actual_makespan": 190,
        "energy": 83.00,
        "cost": 690.67
    }
]

baseline = EXPERIMENTS[0]
optimized = EXPERIMENTS[1]

cost_reduction = (
    (baseline["cost"] - optimized["cost"])
    / baseline["cost"]
) * 100

energy_reduction = (
    (baseline["energy"] - optimized["energy"])
    / baseline["energy"]
) * 100

print("SHIFTForge AI - EXPERIMENT REPORT")
print("--------------------------------")

print(f"Cost reduction: {cost_reduction:.2f}%")
print(f"Energy reduction: {energy_reduction:.2f}%")

print(
    f"Additional production time: "
    f"{optimized['actual_makespan'] - baseline['actual_makespan']} minutes"
)