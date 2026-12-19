
from optimizer import (
    JOBS,
    optimize_schedule
)

# Machine failure at minute 50.
BREAKDOWN_TIME = 50
FAILED_MACHINE = "CNC-03"

# CNC-03 was processing JOB-01.
# JOB-01 is assumed to restart from the beginning.
#
# JOB-02 and JOB-03 are allowed to finish their
# existing operations by minute 90.

RESCHEDULE_TIME = 90

PENDING_JOBS = [
    job for job in JOBS
    if job["id"] in ["JOB-01", "JOB-04", "JOB-05"]
]

print("\n======================================")
print(" SHIFTFORGE AI - BREAKDOWN RECOVERY")
print("======================================")

print(f"\nMachine failure: {FAILED_MACHINE}")
print(f"Failure time: {BREAKDOWN_TIME} minutes")

print("\nExisting unaffected jobs:")
print("JOB-02: CNC-02, 0-90")
print("JOB-03: CNC-01, 30-90")

print("\nInterrupted job:")
print("JOB-01: CNC-03, interrupted at minute 50")
print("Assumption: restart full operation on another machine.")

print("\nReoptimization begins at minute 90.")

result = optimize_schedule(
    max_makespan=360,
    unavailable_machines={FAILED_MACHINE},
    earliest_start=RESCHEDULE_TIME,
    jobs_to_schedule=PENDING_JOBS,
    allow_late=True
)

if result is None:
    print("\nNo feasible recovery schedule found.")

else:
    print("\n========== REVISED PRODUCTION PLAN ==========")

    for task in result["schedule"]:

        print(
            f"{task['job_id']} | "
            f"{task['machine']} | "
            f"{task['start']} - {task['finish']} | "
            f"Energy: {task['energy']:.2f} kWh | "
            f"Cost: Rs. {task['cost']:.2f}"
        )

    print("\n========== RECOVERY REPORT ==========")

    print("Failed machine:", FAILED_MACHINE)
    print("Jobs rescheduled:", len(result["schedule"]))
    print("Revised makespan:", result["actual_makespan"])
    print("Remaining-job energy:", round(result["energy"], 2), "kWh")
    print("Remaining-job cost: Rs.", round(result["cost"], 2))
    print("Solver status:", result["status"])

    assert all(
        task["machine"] != FAILED_MACHINE
        for task in result["schedule"]
    )

    assert all(
        task["start"] >= RESCHEDULE_TIME
        for task in result["schedule"]
    )

    print("\nSUCCESS: Failed machine excluded.")
    print("SUCCESS: Revised schedule respects recovery time.")
