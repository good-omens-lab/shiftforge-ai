# ShiftForge AI

**Production scheduling that accounts for energy cost, deadlines and machine disruptions.**

Good Omens · IIT Patna · Thermax InnoMax 2.0

[Launch the frontend](https://shiftforge-frontend-preview.vercel.app) · [Original submitted link](https://shiftforge-team-unified.onrender.com) · [Regression evidence](https://github.com/good-omens-lab/shiftforge-ai/actions/runs/50593376649) · [Integration evidence](https://github.com/good-omens-lab/shiftforge-ai/actions/runs/50593376629)

## Results at a glance

| Metric | Baseline | Optimized |
|---|---:|---:|
| Processing electricity cost | ₹33.68 | ₹30.41 |
| Processing energy | 4.1068 kWh | 3.8668 kWh |
| Makespan | 40 min | 40 min |
| Mean tardiness (risk comparison) | 7.01 min | 5.90 min |

The first three rows describe the six-job FIFO/MILP experiment. The final row compares nominal and risk-aware schedules across 500 synthetic holdout scenarios. These are simulated results, not measured plant savings.

## Three-minute jury walkthrough

1. Open the unified application and allow the free hosting service to wake up.
2. Compare FIFO and MILP cost and energy in ML & uncertainty intelligence.
3. Use factory playback to inspect machine allocation over time.
4. Change the delay penalty in the reliability trade-off panel to compare existing schedules.
5. Open Disruption Lab and simulate CNC-02 unavailable from minute 20 for 15 minutes. Inspect the before/after schedule and J1 reassignment to M3.
6. Explain that the separate five-job CP-SAT example is not a like-for-like comparison with the six-job experiment.

## Live demonstrations

- [Unified team application](https://shiftforge-team-unified.onrender.com) — React + FastAPI, ML/MILP and CP-SAT; staging branch `integration/team-unified`. Render deployment confirmed live; browser acceptance passed.
- [Research control room](https://shiftforge-control-room.onrender.com/control-room) — separate research prototype.
- [Team integration CI](https://github.com/good-omens-lab/shiftforge-ai/actions/runs/50510838393) — passed before deployment packaging.

Free hosting may require a cold start. All scenarios are synthetic; the five-job CP-SAT and six-job ML benchmarks are distinct.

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
- `backend/`, `frontend/`: integrated FastAPI and React application; `ml/`, `data/`: planned workstreams

See [prototype notes](prototype/README.md) and [contribution guidance](CONTRIBUTING.md).

## Team
All members are CSE students at IIT Patna, with equal team voting rights. Responsibilities below distinguish recorded technical leadership from assigned validation work.

| Member | Technical responsibility |
|---|---|
| Rahul Kumar Sahoo — Team Lead | End-to-end architecture, AI/ML, MILP optimization, full-stack integration, testing and release engineering |
| Prashant Raj | Research methodology and validation support (assigned); pending validation covered by team lead |
| Aman Kumar | React frontend, FastAPI, CP-SAT and industrial simulation contribution |

See the [contribution audit](docs/contribution-audit-2026-12-19.md) for evidence and limitations. Faculty mentor consent confirmed by the team lead on 20 December 2026.

## Round 1 reference results
All synthetic; supplied verified reference figures for revision `f42e8fc`: FIFO INR 33.68 vs optimized INR 30.41 (9.7% lower), 40 min makespan both. Risk-aware vs nominal MILP across 500 scenarios: mean tardiness 7.01 to 5.90 min, on-time 21.4% to 28.4%, mean cost INR 30.03 to 30.16 (+0.4%). Outage recovery: M2 unavailable from minute 20 for 15 min; J1 moves M2 to M3, makespan 40 to 45 min. Historical run reported 21 passing unit tests. Industrial pilot WAPE, interval coverage and recovery latency are targets only. These reference results have not been rerun in this documentation update.

## Reproduction evidence — 19 December 2026
[CI run 50464390550](https://github.com/good-omens-lab/shiftforge-ai/actions/runs/50464390550) on commit `38fa3bdb022edaf1d6a10fc6173e54fdb35916db` passed 21 tests in 1.098 s and reproduced FIFO INR 33.6805 and MILP INR 30.4142, energy 4.1068 and 3.8668 kWh respectively, both 40 min and zero tardiness. Synthetic only. The separate `prototype/verify_reproduction.py` gate was not invoked by this run; a later CI run 50470716593 passed the reproduction gate. Alternative local environment discrepancies have not been causally isolated.

## Unified release — December 19, 2026

Render reports revision `d1909b7` live. The seven modules include custom deterministic MILP orders, configurable six-job outage recovery, solver-driven factory playback, estimated emissions and a holdout decision audit. The five-job CP-SAT scenario remains separate. API regression and Chromium acceptance passed on the pinned Ubuntu 24.04 runner. All results are synthetic. Carbon estimates use an editable illustrative factor; no measured plant savings are claimed.

- [Live application](https://shiftforge-team-unified.onrender.com)
- [Latest browser acceptance run](https://github.com/good-omens-lab/shiftforge-ai/actions/runs/50516694781)

## Main integration
PR #4 merged with history preserved at `9855ae7`. Post-merge validation passed in [run 50517296744](https://github.com/good-omens-lab/shiftforge-ai/actions/runs/50517296744) (22 tests, pinned reproduction and scaling).

## Round 1 validation upgrade — 20 December 2026

Training rejects missing columns, non-finite/nonpositive measurements and fewer than four distinct run IDs. Group-held-out MAE and WAPE are reported against a median baseline. Four new regression tests cover evaluation and malformed inputs. [CI run 50592995210](https://github.com/good-omens-lab/shiftforge-ai/actions/runs/50592995210) passed on `1f041fd969df01164785742cde73b8a062b7ce53`. Local Python 3.12.16, NumPy 2.3.5, pandas 2.2.3, scikit-learn 1.8.0 and SciPy 1.17.0: 26 tests passed; synthetic smoke WAPE 8.29% duration, 13.89% energy, versus median 41.71% and 42.08% (20 held-out run IDs). This local environment differs from pinned CI. These are synthetic estimates, not factory predictions or validation. Pilot WAPE, interval coverage and recovery SLA remain targets. Pending independent research evaluation is covered by the team lead without attributing completed work to the original assignee.
