# ShiftForge AI — Control Room release and differentiators
19 December 2026 | Good Omens | development branch v2/control-room

Live: https://shiftforge-control-room.onrender.com/control-room
Deployed revision: 3e27803f9ba039e1a8cdd98147aa84d9cee8c7d5 (Render live confirmed).
Integration: https://github.com/good-omens-lab/shiftforge-ai/actions/runs/50495426984
Regression: https://github.com/good-omens-lab/shiftforge-ai/actions/runs/50495426993
Both workflows passed; full browser interaction acceptance remains pending.

## Differentiators (not claims of market-first originality)
- Machine-specific ML estimates feed energy-aware MILP scheduling.
- Risk-aware candidate selection uses separate Monte Carlo selection and holdout scenarios.
- Operator-adjustable delay penalty compares cost/reliability trade-offs.
- Outage recovery recomputes remaining work; before/after Gantt and job decision audit.
- Solver-linked factory playback, machine inspection, utilization, cost and queue.
- Separate editable deterministic order studio, tariff and power settings; not the ML engine.
- CSV schedule export, printable reports, theme controls, benchmark JSON API.

## Synthetic evidence
FIFO INR 33.68 vs nominal 30.41; 40 min both. Holdout 500: tardiness 7.01 vs 5.90 min, on-time 21.4% vs 28.4%, mean cost 30.03 vs 30.16 INR. M2 outage 20–35 min: J1 moves M2 to M3; makespan 45 vs 40 min. No real plant validation.
## Next gates
Browser acceptance, sustainability accounting with explicit assumptions, neural network comparison, true 3D (current SVG/CSS), reproducible experiment history. No claim these are implemented. Keep Round 1 PPT/ZIP and validated source archive unchanged. Mentor consent, collective approval and portal submission pending.
