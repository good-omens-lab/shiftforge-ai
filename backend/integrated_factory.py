
import simpy

from optimizer import (
    MACHINES,
    TARIFF_PERIODS,
    optimize_schedule,
    calculate_energy_cost
)


# ==========================================
# 1. SIMULATION ENGINE
# ==========================================

def process_job(env, task, resources, results):

    machine_name = task["machine"]
    planned_start = task["start"]

    # Wait until the optimizer's planned start time
    if planned_start > env.now:
        yield env.timeout(planned_start - env.now)

    with resources[machine_name].request() as request:

        yield request

        actual_start = env.now

        print(
            f"{actual_start}: {task['job_id']} STARTED "
            f"on {machine_name}"
        )

        yield env.timeout(task["duration"])

        actual_finish = env.now

        power = MACHINES[machine_name]["power_kw"]

        energy, cost = calculate_energy_cost(
            actual_start,
            task["duration"],
            power
        )

        results.append({
            "job_id": task["job_id"],
            "machine": machine_name,
            "planned_start": planned_start,
            "actual_start": actual_start,
            "actual_finish": actual_finish,
            "duration": task["duration"],
            "energy": energy,
            "cost": cost
        })

        print(
            f"{actual_finish}: {task['job_id']} COMPLETED "
            f"| Energy: {energy:.2f} kWh "
            f"| Cost: Rs. {cost:.2f}"
        )


# ==========================================
# 2. INTEGRATED FACTORY
# ==========================================

def main():

    print("\n====================================")
    print("       SHIFTFORGE AI")
    print(" OR-TOOLS + SIMPY INTEGRATION")
    print("====================================")

    # Step 1: Get optimized schedule
    print("\nGenerating optimized production plan...")

    optimization = optimize_schedule(max_makespan=190)

    if optimization is None:
        print("No feasible production schedule found.")
        return

    schedule = optimization["schedule"]

    print("\nOR-Tools optimization status:",
          optimization["status"])

    # Step 2: Create SimPy environment
    env = simpy.Environment()

    resources = {
        machine: simpy.Resource(env, capacity=1)
        for machine in MACHINES
    }

    results = []

    # Step 3: Pass optimized assignments into SimPy
    print("\n========== SIMULATION START ==========\n")

    for task in schedule:

        print(
            f"PLANNED: {task['job_id']} | "
            f"{task['machine']} | "
            f"{task['start']} - {task['finish']}"
        )

        env.process(
            process_job(env, task, resources, results)
        )

    # Step 4: Execute factory
    env.run()

    # Step 5: Evaluate actual execution
    total_energy = sum(
        item["energy"] for item in results
    )

    total_cost = sum(
        item["cost"] for item in results
    )

    makespan = max(
        item["actual_finish"] for item in results
    )

    # Verify planned and actual execution
    timing_matches = all(
        item["planned_start"] == item["actual_start"]
        for item in results
    )

    print("\n========== INTEGRATED REPORT ==========")

    print(f"Completed jobs: {len(results)}")
    print(f"Factory makespan: {makespan} minutes")
    print(f"Total energy: {total_energy:.2f} kWh")
    print(f"Electricity cost: Rs. {total_cost:.2f}")

    print("\n========== EXECUTION VALIDATION ==========")

    print("All planned start times followed:", timing_matches)

    print(
        "Optimizer energy:",
        f"{optimization['energy']:.2f} kWh"
    )

    print(
        "SimPy energy:",
        f"{total_energy:.2f} kWh"
    )

    print(
        "Optimizer cost:",
        f"Rs. {optimization['cost']:.2f}"
    )

    print(
        "SimPy cost:",
        f"Rs. {total_cost:.2f}"
    )

    print("\n========== MACHINE-WISE ENERGY ==========")

    for machine in MACHINES:

        machine_energy = sum(
            item["energy"]
            for item in results
            if item["machine"] == machine
        )

        print(f"{machine}: {machine_energy:.2f} kWh")

    # Final validation
    if (
        len(results) == len(schedule)
        and timing_matches
        and abs(total_energy - optimization["energy"]) < 0.01
        and abs(total_cost - optimization["cost"]) < 0.01
    ):
        print("\nSUCCESS: Optimizer and SimPy results match.")

    else:
        print("\nWARNING: Execution and optimization differ.")


if __name__ == "__main__":
    main()
