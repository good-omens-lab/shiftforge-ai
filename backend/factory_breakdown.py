
import simpy

MACHINES = ["CNC-01", "CNC-02", "CNC-03"]

JOBS = {
    "CNC-01": [
        {"id": "JOB-01", "time": 120},
        {"id": "JOB-04", "time": 60}
    ],
    "CNC-02": [
        {"id": "JOB-02", "time": 90},
        {"id": "JOB-05", "time": 100}
    ],
    "CNC-03": [
        {"id": "JOB-03", "time": 150}
    ]
}


def machine_worker(env, machine_name, jobs):

    for job in jobs:
        remaining = job["time"]

        print(
            f"{env.now}: {job['id']} started on {machine_name}"
        )

        while remaining > 0:
            start_time = env.now

            try:
                yield env.timeout(remaining)
                remaining = 0

            except simpy.Interrupt:
                elapsed = env.now - start_time
                remaining -= elapsed

                print(
                    f"{env.now}: {machine_name} BROKEN! "
                    f"{job['id']} paused. "
                    f"{remaining} minutes remaining."
                )

                repair_time = 40

                print(
                    f"{env.now}: Repair started on {machine_name}"
                )

                yield env.timeout(repair_time)

                print(
                    f"{env.now}: {machine_name} repaired!"
                )

        print(
            f"{env.now}: {job['id']} completed on {machine_name}"
        )


def cause_breakdown(env, worker):

    yield env.timeout(50)

    worker.interrupt()


env = simpy.Environment()

workers = {}

for machine_name, jobs in JOBS.items():
    workers[machine_name] = env.process(
        machine_worker(env, machine_name, jobs)
    )

# CNC-01 breaks down at minute 50
env.process(
    cause_breakdown(env, workers["CNC-01"])
)

env.run()

print("\nFactory simulation completed!")
