import traceback
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'prototype'))
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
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
        "synthetic": True,
        "scenario_family": "five-job-cp-sat",
        "accounting_scope": "remaining scheduled jobs only" if scenario == "recovery" else "scheduled processing only",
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
    index = Path(__file__).resolve().parents[1] / "frontend" / "dist" / "index.html"
    if index.is_file():
        return FileResponse(index)
    return {"message": "ShiftForge AI API is running"}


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


@app.get("/api/v1/benchmark")
def ml_benchmark():
    from unified import prepare
    d, e, fifo, nominal, risk, ns, rs = prepare()
    def pack(rows):
        return {"jobs": [{"job": int(j)+1, "machine": int(k)+1, "start_min": int(s)*5, "end_min": int(b)*5, "cost_inr": float(cost), "energy_kwh": float(e[j,k])} for j,k,s,b,cost,*_ in rows], "metrics": {"cost_inr": float(sum(r[4] for r in rows)), "makespan_min": int(max(r[3] for r in rows))*5, "energy_kwh": float(sum(e[r[0],r[1]] for r in rows))}}
    def stats(s):
        return {"cost_inr": float(s[0]), "mean_tardiness_min": float(s[1]), "all_on_time_fraction": float(s[2])}
    return {"schema_version": "1.0", "scenario": "synthetic-six-job", "synthetic": True, "schedules": {name: pack(rows) for name,rows in (("fifo",fifo),("nominal",nominal),("risk_aware",risk))}, "holdout": {"scenarios": 500, "nominal": stats(ns), "risk_aware": stats(rs)}}


_dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if _dist.is_dir():
    app.mount("/assets", StaticFiles(directory=_dist / "assets"), name="frontend-assets")


from threading import Lock
from pydantic import BaseModel, Field
_custom_lock = Lock()
class CustomOrder(BaseModel):
    jobs: str = Field(max_length=4000)
    power: str = Field(max_length=40)
    peak: int = Field(ge=1,le=100)
    off: int = Field(ge=1,le=100)

@app.post("/api/v1/custom")
def custom_order(order: CustomOrder):
    from app import run
    try:
        with _custom_lock:
            b,o,x,y,status=run(order.jobs,order.power,order.peak,order.off)
        def pack(rows):
            return [{"job":str(j),"machine":int(k)+1,"start_hour":int(s),"end_hour":int(e)} for j,k,s,e,*_ in rows]
        return {"synthetic":True,"model":"deterministic-milp","fifo":pack(b),"optimized":pack(o),"fifo_metrics":x,"optimized_metrics":y,"solver_status":str(status)}
    except (ValueError,AssertionError) as exc:
        raise HTTPException(422,detail=str(exc))


class OutageInput(BaseModel):
    machine: int = Field(ge=1,le=3)
    start: int = Field(ge=0)
    duration: int = Field(ge=5,le=60)

@app.post("/api/v1/recovery")
def configurable_recovery(order: OutageInput):
    from unified import prepare
    from recovery import recover
    d,e,_,_,chosen,_,_=prepare()
    cap=max(r[3] for r in chosen)
    m,s,t=order.machine,order.start,order.duration
    if s>cap*5 or s%5 or t%5:
        raise HTTPException(422,detail="Use five-minute increments within the original schedule.")
    try:
        out=recover(chosen,d,e,s//5,(m-1,s//5,(s+t)//5),cap+12,due=cap)
        def pack(rows):
            return [{"job":int(j)+1,"machine":int(k)+1,"start_min":int(a)*5,"end_min":int(b)*5,"cost_inr":float(cost)} for j,k,a,b,cost,*_ in rows]
        return {"synthetic":True,"before":pack(chosen),"after":pack(out),"makespan_min":int(max(r[3] for r in out))*5,"cost_inr":float(sum(r[4] for r in out))}
    except (ValueError,RuntimeError,AssertionError) as exc:
        raise HTTPException(422,detail=str(exc))
