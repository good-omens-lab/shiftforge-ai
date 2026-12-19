
import simpy

MACHINES = ["CNC-01", "CNC-02", "CNC-03"]

JOBS = [
    {"id": "JOB-01", "time": 120},
    {"id": "JOB-02", "time": 90},
    {"id": "JOB-03", "time": 150},
    {"id": "JOB-04", "time": 60},
    {"id": "JOB-05", "time": 100}
]


def process_job(env, job, machine_name, machine):

    with machine.request() as request:
        yield request

        print(
            f"{env.now}: {job['id']} started on {machine_name}"
        )

        yield env.timeout(job["time"])

        print(
            f"{env.now}: {job['id']} completed on {machine_name}"
        )


env = simpy.Environment()

machines = {
    name: simpy.Resource(env, capacity=1)
    for name in MACHINES
}

for index, job in enumerate(JOBS):

    machine_name = MACHINES[index % len(MACHINES)]

    env.process(
        process_job(
            env,
            job,
            machine_name,
            machines[machine_name]
        )
    )

env.run()

print("\nFactory simulation completed!")
