# ShiftForge AI

Uncertainty-aware production and energy scheduling for industrial machining facilities. Developed by Good Omens for Thermax InnoMax 2.0.

## Architecture
Job and machine attributes → gradient boosting predictions → MILP scheduling → scenario-based risk comparison → outage recovery → operator review.

## Run locally
Use Python 3.12 in an isolated virtual environment.

```sh
cd prototype
python -m pip install -r requirements.txt
python -m unittest discover -v
python global_solver.py
python train.py --smoke
python integrated.py
python unified.py
```
Open http://127.0.0.1:8000 for the unified local demonstration. The separate `app.py` is a deterministic demonstration.

## Validation
[GitHub Actions](https://github.com/good-omens-lab/shiftforge-ai/actions) runs regression checks and ML smoke tests. Check actual run status before claiming success.

All current benchmark inputs are synthetic. Results are not measured industrial savings. Uncertainty is not calibrated on industrial observations. The prototype assumes single-operation jobs and does not support interruption of running jobs. Operator approval is required; no autonomous equipment control.

## Repository map
- `prototype/`: executable research prototype and unit tests
- `docs/`: design and technical plans
- `backend/`, `frontend/`, `ml/`, `data/`: planned production-oriented workstreams

See [prototype notes](prototype/README.md) and [contribution guidance](CONTRIBUTING.md).

## Team
All members are CSE students at IIT Patna, with equal team voting rights. Responsibilities below distinguish recorded technical leadership from assigned validation work.

| Member | Technical responsibility |
|---|---|
| Rahul Kumar Sahoo — Team Lead | End-to-end architecture, AI/ML, MILP optimization, full-stack integration, testing and release engineering |
| Prashant Raj | Independent ML and optimization validation (assigned) |
| Aman Kumar | Industrial research and application validation (assigned) |

See the [contribution audit](docs/contribution-audit-2026-12-19.md) for evidence and limitations. Faculty mentor consent is pending.

## Round 1 reference results
All synthetic; supplied verified reference figures for revision `f42e8fc`: FIFO INR 33.68 vs optimized INR 30.41 (9.7% lower), 40 min makespan both. Risk-aware vs nominal MILP across 500 scenarios: mean tardiness 7.01 to 5.90 min, on-time 21.4% to 28.4%, mean cost INR 30.03 to 30.16 (+0.4%). Outage recovery: M2 unavailable from minute 20 for 15 min; J1 moves M2 to M3, makespan 40 to 45 min. Reported 21 passing unit tests. WAPE, interval coverage and recovery latency are targets only. These reference results have not been rerun in this documentation update.
