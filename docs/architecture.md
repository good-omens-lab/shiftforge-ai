# ShiftForge AI architecture

Draft for collective review — 18 December 2026

## Design
Modular Python backend (FastAPI), React/TypeScript UI, SQLite persistence. Separate ML, optimization, simulation and evaluation modules; no microservices or autonomous machine control for the prototype.

## Contracts
Use minutes relative to scenario start, kWh, kW and INR; scale to integers inside CP-SAT. Job: id, release_min, due_min, operations. Operation: id, predecessors, eligible_machine_ids, machining_features. Machine: id, capabilities, availability_windows, idle_kw. Prediction: operation_id, machine_id, duration_min, energy_kwh, duration_lower/upper, energy_lower/upper, interval_level. Tariff: start_min, end_min, inr_per_kwh. Schedule entry: operation_id, machine_id, start_min, end_min. Disruption: machine_id, start_min, duration_min. Evaluation: cost_inr, energy_kwh, peak_kw, tardiness_min, completed_jobs, constraint_violations.

## Proposed API
POST /scenarios validates input; POST /scenarios/{id}/predict estimates operation-machine pairs; POST /scenarios/{id}/optimize generates feasible schedules; POST /scenarios/{id}/simulate evaluates disruptions; POST /scenarios/{id}/replan freezes completed operations and respects ongoing operations; GET /scenarios/{id}/results returns comparisons. These are planned endpoints, not implemented.

## Optimization
Enforce precedence, eligibility, release times, machine non-overlap and availability. Treat due dates as soft unless explicitly hard. Use tariff overlap to compute cost, not merely start-time tariff. Compare weighted tardiness, cost and idle energy with explicit scaling. Report infeasible/timeout status rather than claiming optimality. Evaluate uncertainty with held-out disruption scenarios; buffers trade capacity for resilience.

## Integration acceptance
Validate schemas and units; test no overlap, precedence, tariff boundaries, infeasible inputs, frozen work, reproducible scenarios and baseline comparisons. Separate measured from synthetic data. No performance claims until tested.

## Ownership
Rahul: architecture/backend planning and coordination. Prashant: ML/data feasibility. Aman: competitor research/interface concepts. Implementation allocation remains for collective agreement.
