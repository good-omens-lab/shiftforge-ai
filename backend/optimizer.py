
from ortools.sat.python import cp_model


# ============================================================
# 1. FACTORY CONFIGURATION
# ============================================================

MACHINES = {
    "CNC-01": {"power_kw": 12},
    "CNC-02": {"power_kw": 10},
    "CNC-03": {"power_kw": 14},
}


JOBS = [
    {
        "id": "JOB-01",
        "release_time": 0,
        "due_time": 150,
        "processing_times": {
            "CNC-01": 120,
            "CNC-03": 100,
        },
    },
    {
        "id": "JOB-02",
        "release_time": 0,
        "due_time": 120,
        "processing_times": {
            "CNC-02": 90,
            "CNC-03": 110,
        },
    },
    {
        "id": "JOB-03",
        "release_time": 30,
        "due_time": 120,
        "processing_times": {
            "CNC-01": 60,
            "CNC-02": 70,
        },
    },
    {
        "id": "JOB-04",
        "release_time": 60,
        "due_time": 180,
        "processing_times": {
            "CNC-01": 80,
            "CNC-03": 75,
        },
    },
    {
        "id": "JOB-05",
        "release_time": 90,
        "due_time": 210,
        "processing_times": {
            "CNC-02": 100,
            "CNC-03": 80,
        },
    },
]


# Illustrative time-of-use electricity tariffs.
# Rates are in Rs/kWh.
TARIFF_PERIODS = [
    {"start": 0, "end": 60, "rate": 6},
    {"start": 60, "end": 120, "rate": 8},
    {"start": 120, "end": 180, "rate": 12},
    {"start": 180, "end": 360, "rate": 12},
]

HORIZON = 360


# ============================================================
# 2. ENERGY AND COST CALCULATOR
# ============================================================

def calculate_energy_cost(start, duration, power_kw):
    """
    Calculate operating energy and electricity cost.

    Parameters:
        start: Operation start time in minutes.
        duration: Processing duration in minutes.
        power_kw: Machine operating power in kW.

    Returns:
        total_energy: Energy consumption in kWh.
        total_cost: Electricity cost in Rs.
    """

    if start < 0 or duration <= 0 or power_kw <= 0 or start + duration > HORIZON:
        raise ValueError("Operation outside the tariff horizon or invalid load")
    finish = start + duration

    total_energy = 0.0
    total_cost = 0.0

    for period in TARIFF_PERIODS:

        overlap_start = max(start, period["start"])
        overlap_end = min(finish, period["end"])

        if overlap_start >= overlap_end:
            continue

        minutes = overlap_end - overlap_start

        energy = power_kw * minutes / 60.0

        cost = energy * period["rate"]

        total_energy += energy
        total_cost += cost

    return total_energy, total_cost


# ============================================================
# 3. REUSABLE CP-SAT OPTIMIZER
# ============================================================

def optimize_schedule(
    max_makespan,
    unavailable_machines=None,
    earliest_start=0,
    jobs_to_schedule=None,
    allow_late=False,
):
    """
    Optimize production scheduling using OR-Tools CP-SAT.

    Parameters
    ----------
    max_makespan:
        Maximum permitted absolute completion time.

    unavailable_machines:
        Machines excluded from the optimization.
        Example: {"CNC-03"}

    earliest_start:
        Earliest time at which newly scheduled jobs can start.

    jobs_to_schedule:
        Specific jobs to optimize.
        Defaults to all factory jobs.

    allow_late:
        False:
            Jobs must finish before their deadlines.

        True:
            Deadlines are relaxed up to the simulation horizon.
            Useful during breakdown recovery.

    Returns:
        Dictionary containing schedule, energy, cost,
        makespan and solver status.

        Returns None if no feasible schedule exists.
    """

    unavailable_machines = set(unavailable_machines or [])

    jobs = JOBS if jobs_to_schedule is None else list(jobs_to_schedule)

    if len({job["id"] for job in jobs}) != len(jobs):
        raise ValueError("Duplicate job IDs")
    if any(job["release_time"] < 0 or job["due_time"] < 0 for job in jobs):
        raise ValueError("Negative job time")
    if not jobs:
        raise ValueError("No jobs were supplied to the optimizer.")

    if not 0 <= earliest_start <= HORIZON:
        raise ValueError(
            f"earliest_start must be between 0 and {HORIZON}."
        )

    if max_makespan < 0:
        raise ValueError("max_makespan cannot be negative.")

    unknown_machines = unavailable_machines - set(MACHINES)

    if unknown_machines:
        raise ValueError(
            f"Unknown unavailable machines: {sorted(unknown_machines)}"
        )

    model = cp_model.CpModel()

    machine_intervals = {
        machine: [] for machine in MACHINES
    }

    job_choices = {}

    job_end_expressions = {}

    candidate_information = {}

    # --------------------------------------------------------
    # Generate possible job-machine-start combinations
    # --------------------------------------------------------

    for job in jobs:

        job_id = job["id"]

        choices = []

        end_expression = []

        job_earliest_start = max(
            job["release_time"],
            earliest_start,
        )

        if allow_late:

            latest_finish = HORIZON

        else:

            latest_finish = min(
                HORIZON,
                job["due_time"],
            )

        for machine, duration in job["processing_times"].items():

            if machine not in MACHINES:
                raise ValueError(
                    f"{job_id} references unknown machine {machine}."
                )

            if duration <= 0:
                raise ValueError(
                    f"Processing time for {job_id} on {machine} "
                    "must be positive."
                )

            if machine in unavailable_machines:
                continue

            last_start = min(latest_finish, max_makespan) - duration

            if last_start < job_earliest_start:
                continue

            power = MACHINES[machine]["power_kw"]

            # Enumerate every feasible integer start minute.
            for start in range(
                job_earliest_start,
                last_start + 1
            ):

                finish = start + duration

                energy, cost = calculate_energy_cost(
                    start,
                    duration,
                    power,
                )

                choice = model.NewBoolVar(
                    f"{job_id}_{machine}_{start}"
                )

                interval = model.NewOptionalIntervalVar(
                    start,
                    duration,
                    finish,
                    choice,
                    f"interval_{job_id}_{machine}_{start}",
                )

                machine_intervals[machine].append(interval)

                choices.append(choice)

                end_expression.append(
                    finish * choice
                )

                candidate_information[choice.Index()] = {
                    "job_id": job_id,
                    "machine": machine,
                    "start": start,
                    "finish": finish,
                    "duration": duration,
                    "energy": energy,
                    "cost": cost,
                }

        if not choices:

            print(
                f"No eligible candidate for {job_id}. "
                "Check machine availability, release times, "
                "deadlines and simulation horizon."
            )

            return None

        # Exactly one machine/start combination per job.
        model.Add(sum(choices) == 1)

        job_choices[job_id] = choices

        job_end_expressions[job_id] = sum(end_expression)

    # --------------------------------------------------------
    # Machine capacity constraints
    # --------------------------------------------------------

    for machine in MACHINES:

        if machine_intervals[machine]:

            # A machine cannot process overlapping jobs.
            model.AddNoOverlap(
                machine_intervals[machine]
            )

    # --------------------------------------------------------
    # Makespan constraint
    # --------------------------------------------------------

    makespan = model.NewIntVar(
        0,
        HORIZON,
        "makespan",
    )

    for end_expression in job_end_expressions.values():

        model.Add(
            makespan >= end_expression
        )

    model.Add(
        makespan <= min(max_makespan, HORIZON)
    )

    # --------------------------------------------------------
    # Objective function
    # --------------------------------------------------------

    # Electricity cost is the primary objective.
    # Makespan is the secondary objective.

    # kW * minutes * INR/kWh is exactly 60 times cost in rupees.
    # Integer inputs allow exact comparisons without per-job paise rounding.
    scaled_cost = sum(
        round(candidate_information[v.Index()]["cost"] * 60) * v
        for choices in job_choices.values() for v in choices
    )
    model.Minimize(scaled_cost * (HORIZON + 1) + makespan)

    # --------------------------------------------------------
    # Solve optimization model
    # --------------------------------------------------------

    solver = cp_model.CpSolver()

    solver.parameters.max_time_in_seconds = 30
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 42

    status = solver.Solve(model)

    if status not in (
        cp_model.OPTIMAL,
        cp_model.FEASIBLE
    ):

        print(
            f"No feasible schedule for maximum makespan "
            f"{max_makespan} minutes."
        )

        return None

    # --------------------------------------------------------
    # Extract optimized schedule
    # --------------------------------------------------------

    schedule = []

    for choices in job_choices.values():

        for choice in choices:

            if solver.Value(choice):

                schedule.append(
                    candidate_information[
                        choice.Index()
                    ].copy()
                )

    schedule.sort(
        key=lambda item: (
            item["start"],
            item["machine"]
        )
    )

    total_energy = sum(
        item["energy"] for item in schedule
    )

    total_cost = sum(
        item["cost"] for item in schedule
    )

    actual_makespan = max(
        item["finish"] for item in schedule
    )

    # --------------------------------------------------------
    # Display optimization results
    # --------------------------------------------------------

    print("\n========== OPTIMIZED PRODUCTION PLAN ==========\n")

    for item in schedule:

        print(
            f"{item['job_id']} | "
            f"{item['machine']} | "
            f"Start: {item['start']} | "
            f"Finish: {item['finish']} | "
            f"Energy: {item['energy']:.2f} kWh | "
            f"Cost: Rs. {item['cost']:.2f}"
        )

    print("\n========== OPTIMIZATION REPORT ==========\n")

    print(f"Jobs scheduled: {len(schedule)}")

    print(f"Makespan: {actual_makespan} minutes")

    print(f"Total energy: {total_energy:.2f} kWh")

    print(f"Electricity cost: Rs. {total_cost:.2f}")

    print("Solver status:", solver.StatusName(status))

    return {
        "max_makespan": max_makespan,
        "actual_makespan": actual_makespan,
        "energy": total_energy,
        "cost": total_cost,
        "status": solver.StatusName(status),
        "schedule": schedule,
    }


# ============================================================
# 4. EXPERIMENTS AND PARETO ANALYSIS
# ============================================================

def run_experiments():

    limits = [
        180,
        185,
        190,
        195,
        200,
        210,
    ]

    results = []

    print("\n========== AUTOMATIC EXPERIMENTS ==========")

    for limit in limits:

        print(
            f"\nTesting maximum makespan: {limit} minutes"
        )

        result = optimize_schedule(limit)

        if result is not None:

            results.append(result)

    # --------------------------------------------------------
    # Comparison report
    # --------------------------------------------------------

    print("\n========== COMPARISON REPORT ==========")

    print(
        f"{'Limit':<12}"
        f"{'Actual':<12}"
        f"{'Energy':<15}"
        f"{'Cost':<15}"
        f"{'Status'}"
    )

    for result in results:

        print(
            f"{result['max_makespan']:<12}"
            f"{result['actual_makespan']:<12}"
            f"{result['energy']:<15.2f}"
            f"{result['cost']:<15.2f}"
            f"{result['status']}"
        )

    # --------------------------------------------------------
    # Remove duplicate results
    # --------------------------------------------------------

    unique_results = []

    seen = set()

    for result in results:

        key = (
            result["actual_makespan"],
            round(result["energy"], 2),
            round(result["cost"], 2),
        )

        if key not in seen:

            seen.add(key)

            unique_results.append(result)

    # --------------------------------------------------------
    # Pareto-frontier analysis
    #
    # A solution is dominated if another solution has:
    # - Equal or lower makespan
    # - Equal or lower energy consumption
    # - Equal or lower electricity cost
    #
    # With at least one strictly better metric.
    # --------------------------------------------------------

    pareto_results = []

    for candidate in unique_results:

        dominated = False

        for other in unique_results:

            if candidate is other:
                continue

            no_worse = (
                other["actual_makespan"]
                <= candidate["actual_makespan"]

                and other["energy"]
                <= candidate["energy"]

                and other["cost"]
                <= candidate["cost"]
            )

            strictly_better = (
                other["actual_makespan"]
                < candidate["actual_makespan"]

                or other["energy"]
                < candidate["energy"]

                or other["cost"]
                < candidate["cost"]
            )

            if no_worse and strictly_better:

                dominated = True

                break

        if not dominated:

            pareto_results.append(candidate)

    # --------------------------------------------------------
    # Display Pareto-optimal schedules
    # --------------------------------------------------------

    print("\n========== PARETO-OPTIMAL SCHEDULES ==========")

    for result in pareto_results:

        print(
            f"Makespan: {result['actual_makespan']} min | "
            f"Energy: {result['energy']:.2f} kWh | "
            f"Cost: Rs. {result['cost']:.2f}"
        )

    return results, pareto_results


# ============================================================
# 5. MAIN EXECUTION
# ============================================================

if __name__ == "__main__":

    run_experiments()
