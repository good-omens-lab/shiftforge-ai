
from optimizer import (
    MACHINES,
    JOBS,
    TARIFF_PERIODS,
    calculate_energy_cost
)


def create_baseline():

    machine_available = {
        machine: 0 for machine in MACHINES
    }

    schedule = []

    for job in JOBS:

        candidates = []

        for machine, duration in job["processing_times"].items():

            start = max(
                machine_available[machine],
                job["release_time"]
            )

            finish = start + duration

            if finish > job["due_time"]:
                continue

            candidates.append({
                "job_id": job["id"],
                "machine": machine,
                "start": start,
                "finish": finish,
                "duration": duration
            })

        if not candidates:
            raise ValueError(
                f"Greedy baseline cannot schedule {job['id']} "
                "without missing its deadline."
            )

        selected = min(
            candidates,
            key=lambda item: item["finish"]
        )

        machine_available[selected["machine"]] = (
            selected["finish"]
        )

        schedule.append(selected)

    return schedule


def main():

    schedule = create_baseline()

    total_energy = 0
    total_cost = 0

    print("\n========== DEADLINE-AWARE BASELINE ==========\n")

    for task in schedule:

        power = MACHINES[task["machine"]]["power_kw"]

        energy, cost = calculate_energy_cost(
            task["start"],
            task["duration"],
            power
        )

        total_energy += energy
        total_cost += cost

        print(
            f"{task['job_id']} | "
            f"{task['machine']} | "
            f"Start: {task['start']} | "
            f"Finish: {task['finish']} | "
            f"Energy: {energy:.2f} kWh | "
            f"Cost: Rs. {cost:.2f}"
        )

    makespan = max(
        task["finish"] for task in schedule
    )

    print("\n========== BASELINE REPORT ==========\n")

    print(f"Completed jobs: {len(schedule)}")
    print(f"Makespan: {makespan} minutes")
    print(f"Total energy: {total_energy:.2f} kWh")
    print(f"Electricity cost: Rs. {total_cost:.2f}")


if __name__ == "__main__":
    main()
