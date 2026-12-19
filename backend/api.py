import traceback
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from optimizer import MACHINES, JOBS, optimize_schedule, calculate_energy_cost

app = FastAPI(
    title="ShiftForge AI API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



def normalize_schedule(result):
    schedule = result.get("schedule", [])

    if not schedule:
        raise ValueError("Optimizer returned an empty schedule.")

    normalized = []

    for item in schedule:
        job = item.get("job_id")
        machine = item.get("machine")
        start = item.get("start")
        end = item.get("finish")

        if job is None or machine is None or start is None or end is None:
            raise ValueError(f"Invalid schedule row: {item}")

        start = int(start)
        end = int(end)

        if machine not in MACHINES:
            raise ValueError(f"Unknown machine: {machine}")

        power = MACHINES[machine]["power_kw"]

        energy, cost = calculate_energy_cost(
            start,
            end - start,
            power
        )

        normalized.append({
            "job": job,
            "machine": machine,
            "start": start,
            "end": end,
            "duration": end - start,
            "energy_kwh": round(energy, 2),
            "cost_rupees": round(cost, 2)
        })

    return normalized



def create_response(result, scenario):
    schedule = normalize_schedule(result)

    energy_by_machine = {}

    for row in schedule:
        machine = row["machine"]
        energy_by_machine[machine] = (
            energy_by_machine.get(machine, 0) + row["energy_kwh"]
        )

    return {
        "scenario": scenario,
        "solver_status": str(result.get("status", "UNKNOWN")),
        "scheduled_jobs": len(schedule),
        "makespan": result.get("actual_makespan"),
        "energy_kwh": round(
            sum(row["energy_kwh"] for row in schedule), 2
        ),
        "cost_rupees": round(
            sum(row["cost_rupees"] for row in schedule), 2
        ),
        "schedule": schedule,
        "energy_by_machine": [
            {"name": machine, "value": round(value, 2)}
            for machine, value in energy_by_machine.items()
        ]
    }


@app.get("/")
def home():
    return {
        "message": "ShiftForge AI API is running"
    }


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/schedule")
def get_schedule(scenario: str = "normal"):

    try:
        if scenario == "normal":

            result = optimize_schedule(
                max_makespan=190
            )

        
        elif scenario == "recovery":

            recovery_job_ids = ["JOB-01", "JOB-04", "JOB-05"]

            recovery_jobs = [
                job for job in JOBS
                if job["id"] in recovery_job_ids
            ]

            result = optimize_schedule(
                max_makespan=360,
                unavailable_machines={"CNC-03"},
                earliest_start=90,
                jobs_to_schedule=recovery_jobs,
                allow_late=True
            )

        else:
            raise HTTPException(
                status_code=400,
                detail="Invalid scenario"
            )

        return create_response(result, scenario)

    except HTTPException:
        raise

    except Exception as error:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
