
import simpy

# ==========================================
# 1. FACTORY CONFIGURATION
# ==========================================

MACHINES = {
    "CNC-01": {
        "capabilities": ["milling", "drilling"],
        "power_kw": 12
    },

    "CNC-02": {
        "capabilities": ["turning", "drilling"],
        "power_kw": 10
    },

    "CNC-03": {
        "capabilities": ["milling", "turning"],
        "power_kw": 14
    }
}


# ==========================================
# 2. PRODUCTION JOBS
# Processing times are machine-specific.
# ==========================================

JOBS = [
    {
        "id": "JOB-01",
        "operation": "milling",
        "processing_times": {
            "CNC-01": 120,
            "CNC-03": 100
        }
    },

    {
        "id": "JOB-02",
        "operation": "turning",
        "processing_times": {
            "CNC-02": 90,
            "CNC-03": 110
        }
    },

    {
        "id": "JOB-03",
        "operation": "drilling",
        "processing_times": {
            "CNC-01": 60,
            "CNC-02": 70
        }
    },

    {
        "id": "JOB-04",
        "operation": "milling",
        "processing_times": {
            "CNC-01": 80,
            "CNC-03": 75
        }
    },

    {
        "id": "JOB-05",
        "operation": "turning",
        "processing_times": {
            "CNC-02": 100,
            "CNC-03": 80
        }
    }
]


# ==========================================
# 3. ENERGY CONFIGURATION
# ==========================================

# Illustrative flat tariff, not a verified
# electricity tariff for a particular factory.
ELECTRICITY_RATE = 8.0  # Rs per kWh

# Illustrative time-of-use tariff schedule
TARIFF_PERIODS = [
    {"start": 0, "end": 60, "rate": 6.0},
    {"start": 60, "end": 120, "rate": 8.0},
    {"start": 120, "end": 180, "rate": 12.0}
]


def calculate_energy_cost(start, duration, power_kw):

    finish = start + duration

    total_energy = 0
    total_cost = 0

    for period in TARIFF_PERIODS:

        overlap_start = max(start, period["start"])
        overlap_end = min(finish, period["end"])

        if overlap_start >= overlap_end:
            continue

        operating_minutes = overlap_end - overlap_start

        energy = power_kw * operating_minutes / 60

        cost = energy * period["rate"]

        total_energy += energy
        total_cost += cost

    return total_energy, total_cost



# ==========================================
# 4. SCHEDULING ENGINE
# Greedy earliest-completion-time baseline
# ==========================================

def create_schedule():

    machine_available_at = {
        name: 0 for name in MACHINES
    }

    schedule = []

    for job in JOBS:

        candidates = []

        for machine_name, processing_time in (
            job["processing_times"].items()
        ):

            machine = MACHINES[machine_name]

            # Verify machine capability
            if job["operation"] not in machine["capabilities"]:
                continue

            start_time = machine_available_at[machine_name]

            finish_time = start_time + processing_time

            candidates.append({
                "machine": machine_name,
                "start": start_time,
                "finish": finish_time,
                "duration": processing_time
            })

        if not candidates:
            raise ValueError(
                f"No eligible machine for {job['id']}"
            )

        # Choose the eligible machine with earliest finish
        selected = min(
            candidates,
            key=lambda item: item["finish"]
        )

        machine_name = selected["machine"]

        machine_available_at[machine_name] = (
            selected["finish"]
        )

        schedule.append({
            "job_id": job["id"],
            "operation": job["operation"],
            "machine": machine_name,
            "start": selected["start"],
            "finish": selected["finish"],
            "duration": selected["duration"]
        })

    return schedule


# ==========================================
# 5. SIMULATION ENGINE
# ==========================================

def process_job(env, task, resources, results):

    machine_name = task["machine"]

    # Wait until the scheduled start time
    yield env.timeout(task["start"] - env.now)

    with resources[machine_name].request() as request:

        yield request

        print(
            f"{env.now}: {task['job_id']} started "
            f"on {machine_name}"
        )

        yield env.timeout(task["duration"])

        machine_power = MACHINES[machine_name]["power_kw"]

        energy, cost = calculate_energy_cost(
            task["start"],
            task["duration"],
            machine_power
        )

        results.append({
            "job_id": task["job_id"],
            "machine": machine_name,
            "start": task["start"],
            "finish": env.now,
            "duration": task["duration"],
            "energy_kwh": energy,
            "cost": cost
        })

        print(
            f"{env.now}: {task['job_id']} completed "
            f"on {machine_name} | "
            f"Energy: {energy:.2f} kWh"
        )


# ==========================================
# 6. FACTORY EXECUTION
# ==========================================


# ==========================================
# 6. FACTORY EXECUTION
# ==========================================

def main():

    # Create simulation environment
    env = simpy.Environment()

    # Create machine resources
    resources = {
        name: simpy.Resource(env, capacity=1)
        for name in MACHINES
    }

    # Generate schedule
    schedule = create_schedule()

    # Store completed job results
    results = []

    print("\n========== PRODUCTION PLAN ==========\n")

    # Display production plan and start processes
    for task in schedule:

        print(
            f"{task['job_id']} | "
            f"{task['operation']} | "
            f"{task['machine']} | "
            f"Start: {task['start']} | "
            f"Finish: {task['finish']}"
        )

        env.process(
            process_job(env, task, resources, results)
        )

    # Run factory simulation
    print("\n========== FACTORY SIMULATION ==========\n")

    env.run()

    # ==========================================
    # 7. PERFORMANCE REPORT
    # ==========================================

    total_energy = sum(
        item["energy_kwh"] for item in results
    )

    total_cost = sum(
        item["cost"] for item in results
    )

    makespan = max(
        item["finish"] for item in results
    )

    print("\n========== FACTORY REPORT ==========\n")

    print(f"Completed jobs: {len(results)}")
    print(f"Factory makespan: {makespan} minutes")
    print(f"Total energy: {total_energy:.2f} kWh")
    print(f"Electricity cost: Rs. {total_cost:.2f}")

    print("\nMachine-wise energy:")

    for machine_name in MACHINES:

        machine_energy = sum(
            item["energy_kwh"]
            for item in results
            if item["machine"] == machine_name
        )

        print(
            f"{machine_name}: {machine_energy:.2f} kWh"
        )

    print("\nSimulation completed successfully!")


# Execute only when this file is run directly
if __name__ == "__main__":
    main()
