# ShiftForge AI — Round 1 technical plan

18 December 2026 | Draft for collective review

## Scope
CNC job-shop scheduling: predict operation duration and energy with uncertainty, optimize feasible schedules, and recover from disruptions. Operator approval required; no autonomous control.

## Architecture
Orders, operation precedence, eligible machines, calendars and tariffs → regression and calibrated prediction intervals → OR-Tools CP-SAT → SimPy disruption evaluation → FastAPI and React scheduling interface. Proposed stack: Python, scikit-learn, LightGBM, TypeScript, Plotly, SQLite.

## Data and evidence leads
- https://data.mendeley.com/datasets/gtvvwmz7r7/1
- https://data.mendeley.com/datasets/7cghj7fffp/1
- https://github.com/hamcruise/FJSP-TOU
- https://www.nist.gov/publications/generalized-data-driven-energy-prediction-model-uncertainty-milling-machine-tool-using

Inspect schemas, licenses and compatibility before use. Label synthetic combinations. Energy-aware scheduling is established; verify competitor capabilities before claiming novelty.

## Evaluation
Compare FIFO, earliest due date, deterministic energy-aware scheduling and ML-assisted scheduling. Proposed targets, not measured results: >=5% cost reduction, no nominal throughput loss, zero hard constraint violations, energy WAPE <=15%, approximately 90% empirical coverage of 90% intervals, replanning <10 seconds on a defined small instance. Report kWh, cost, emissions, tardiness and peak demand separately.

## Workstreams (proposed)
- Prashant: ML algorithms, datasets, feasibility.
- Aman: existing industrial solutions, limitations, interface concepts.
- Rahul: architecture, backend planning, coordination and submission.

## Milestones
Initial research: Dec 18, 8 PM IST. Round 1 deadline: Dec 20, 11:59 PM IST. Functional prototype by week 10; validation by week 12. Pending collective confirmation, faculty mentor, data inspection, competitor verification and presentation completion. No trained model or measured savings yet.

Shared research document: https://docs.google.com/document/d/1IbhMIVWWIuGfPGhfC-NzkxwApUhi4FFC_d15TC1CRgg/edit
