# ShiftForge AI — proposed scope v0.1

Status: draft for team review, 2026-12-18. No implemented model or measured savings.

## Prototype
CNC workshop scheduling decision support: predict job duration and energy with uncertainty, optimize schedules using CP-SAT, simulate disruptions and replan remaining jobs. Operator approval required; no machine control.

## Modules
- data: validate orders, operations, machine eligibility, calendars, tariffs and energy measurements.
- ml: compare regression and gradient boosting; calibrate prediction intervals on held-out runs.
- backend: enforce precedence, machine exclusivity and availability; optimize energy cost, idle energy and tardiness.
- frontend: compare schedules, display Gantt chart, explain trade-offs and request approval.
- tests: constraint feasibility, reproducible scenarios and disruption recovery.

## Evaluation
Compare FIFO, earliest due date, deterministic energy-aware optimization and ML-assisted optimization. Measure kWh, electricity cost, peak kW, tardiness, prediction MAE, interval coverage and replanning latency. Label synthetic data explicitly.

## Data leads
- https://data.mendeley.com/datasets/gtvvwmz7r7/1
- https://data.mendeley.com/datasets/7cghj7fffp/1
- https://github.com/hamcruise/FJSP-TOU

Inspect schemas and licenses before use. Novelty is not established; compare existing energy-aware scheduling products and research.

## Shared research and submission
- [Research and technical scope](https://docs.google.com/document/d/1IbhMIVWWIuGfPGhfC-NzkxwApUhi4FFC_d15TC1CRgg/edit)
- [Working presentation](https://docs.google.com/presentation/d/1_GwuZmiLPnJk8uFKs3B286pAKk9GN4hC/edit)

Round 1 deadline: 20 December 2026, 11:59 PM. Proposed prototype by week 10, validation in weeks 11–12.
