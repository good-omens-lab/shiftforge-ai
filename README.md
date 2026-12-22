# ShiftForge AI

A planner can compare electricity cost and deadline risk, then move pending work when a machine fails. Good Omens built this synthetic CNC scheduling prototype at IIT Patna for Thermax InnoMax 2.0.

[Open the demo](https://shiftforge-team-unified.onrender.com) · [Three-minute walkthrough and jury questions](docs/jury-guide.md) · [Model and validation](docs/model-and-validation.md) · [Test runs](https://github.com/good-omens-lab/shiftforge-ai/actions)

![Shift planner with the nominal schedule and paired delay simulations](docs/screens/planner.png)

## Six jobs, three machines

| Planned output | First in, first out | Nominal MILP |
|---|---:|---:|
| Processing electricity | ₹33.68 | ₹30.41 |
| Processing energy | 4.1068 kWh | 3.8668 kWh |
| Finish time | 40 min | 40 min |

The modeled electricity cost fell 9.7%. Processing energy fell 5.8%. Both plans finished on time under the point predictions. All data are synthetic. These figures cannot establish plant savings.

| 500 paired holdout simulations | Nominal MILP | Risk-aware plan |
|---|---:|---:|
| Mean total tardiness | 7.01 min | 5.90 min |
| All jobs on time | 21.4% | 28.4% |
| Mean electricity cost | ₹30.03 | ₹30.16 |

The risk-aware plan still missed at least one deadline in 358 simulations. In **Disruption Lab**, take M2 offline from minute 20 to 35. J1 moves to M3 and the last operation ends at minute 45. Jobs already under way stay fixed.

![Before and after the M2 outage using a common time axis](docs/screens/recovery.png)

## How it works

```mermaid
flowchart TD
  UI[React planner] --> API[FastAPI]
  API --> ML[Gradient boosting for minutes and kWh]
  ML --> MILP[Time-indexed MILP]
  MILP --> Risk[Selection and held-out replay]
  Risk --> Recovery[Outage replanning]
  API --> CP[Five-job CP-SAT workshop]
  API --> CSV[Custom hourly orders]
  CP --> Review[Planner review]
  CSV --> Review
  Recovery --> Review
```

The six-job model minimizes tariff-weighted processing cost within FIFO time and lateness limits. Separate seeds select and evaluate schedules. The five-job workshop uses minute-based release dates, deadlines and eligible machines. Its recovery costs cover remaining work only. Custom orders use a third, deterministic model. All playback is simulated.

## Run the full application

Use Python 3.12 and Node 22. From the repository root on Linux or macOS run

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r backend/requirements.txt
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
(cd frontend && npm ci && npm run build)
(cd backend && python -m uvicorn api:app --host 127.0.0.1 --port 8000)
```

Open http://127.0.0.1:8000. The hosted app may take time to wake up. To test, activate the same environment in a second shell at the repository root.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
(cd backend && python -m unittest test_api -v)
(cd prototype && python -m unittest discover -v && python train.py --smoke)
(cd prototype && python integrated.py && python risk_aware.py && python sensitivity.py)
(cd prototype && python verify_reproduction.py --output reproduction.json)
(cd prototype && python benchmark_scale.py > scaling.csv && python global_solver.py)
python -m pip install playwright
python -m playwright install chromium
python tests/browser.py
```

The separate training smoke test holds out entire runs, compares a median predictor and reports interval coverage. See [validation details](docs/model-and-validation.md). The smaller research interface can also run via `cd prototype && python unified.py` with the full app stopped.

## Three-minute demo

Spend 35 seconds comparing FIFO with nominal MILP, then 30 seconds on delay risk. Use 45 seconds for the M2 outage, 30 for playback and custom orders, and 40 for the separate CP-SAT workshop and pilot limits.

## Pilot and limits

Replay one cell’s shift logs with measured energy and actual tariffs. Compare against dispatch decisions on future shifts, track infeasible proposals and ask a planner to review changes. Validate setup times, correlated delays, idle power and interrupted work before any trial affecting production. The prototype has no plant connection or equipment control.

## Good Omens, IIT Patna

All three members study CSE. Rahul Kumar Sahoo leads architecture, ML, MILP, integration, testing and release validation. Aman Kumar contributed React, FastAPI, CP-SAT and simulation work. Prashant Raj’s assigned role is research methodology and validation support. Team lead Rahul Kumar Sahoo confirmed faculty mentor Rahul Mishra’s consent on 20 December 2026.

Earlier planning documents and contribution audits are historical records. [Contribution guidance](CONTRIBUTING.md) and [prototype notes](prototype/README.md) describe the original workstreams.
