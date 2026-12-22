# Good Omens | Jury guide

## 30 seconds

“At minute twenty, the machine due to start the next job fails. Can we move that job without disturbing work already under way? ShiftForge lets a planner try it. In our six-job simulation, the revised plan moves one job and finishes five minutes later. We also show the electricity cost and the risk of missing deadlines. The next test is to replay real shifts alongside a planner before anyone acts on a recommendation.”

## Three minutes

| Time | What to demonstrate |
|---|---|
| 0:00–0:35 | Open [Shift planner](https://shiftforge-team-unified.onrender.com). Switch from FIFO to Nominal MILP. Both finish at minute 40. Point to J6 starting at minute 25 on M3 and the tariff change at minute 30. |
| 0:35–1:05 | Compare the two plans across 500 held-out scenarios. A higher on-time rate still leaves 358 of 500 risk-aware trials with at least one late job. Ask what a late minute costs the workshop. |
| 1:05–1:50 | Open Disruption Lab. Simulate M2 unavailable from minute 20 for 15 minutes. Trace J1 on the two timelines. Then try minute 10. J5 is already running, so recovery stops for an interruption policy. |
| 1:50–2:20 | In playback, choose risk aware and scrub to minute 20. Open Custom Order Studio and explain why this deterministic example uses hours. |
| 2:20–3:00 | Open CNC overview and choose Breakdown scenario. This separate five-job CP-SAT example restarts one job. Close with the pilot and the current evidence limits. |

If hosting is asleep, use the included screenshots and PDF. The screenshots illustrate stored results. Only the running app accepts new inputs.

## Questions to expect

**Why would a plant buy this?** A planner can compare energy and lateness before choosing a dispatch plan, then see exactly which jobs move after an outage. Test it against the site's dispatch rules and commercial scheduler on identical shifts. No competitor or customer study has established an advantage.

**Why use two solvers?** The six-job MILP prices predicted energy over five-minute intervals. The separate CP-SAT workshop checks release times and machine eligibility at minute resolution. They have different inputs and recovery policies. Neither experiment establishes which solver is faster.

**What prevents leakage?** The smoke evaluation splits by run ID before fitting transformations and compares against the training median. The interval model uses a separate calibration subset. The six-job predictor uses a different synthetic generator. A plant pilot should also hold out later dates and unseen part families.

**Why is the on-time rate low?** The horizon is tight. A single five-minute overrun can break the common deadline. Test realistic buffers, correlated delays and due dates before promising service levels. A 25% independent overrun probability is an assumption.

**What do the intervals prove?** Only that the evaluation runs. Fifteen calibration runs and twenty test runs are too few for a reliability claim. Wide intervals can cover every held-out run and still have little practical value.

**When is the risk plan worthwhile?** At the observed averages the extra ₹0.13045 buys 1.11 fewer total late minutes, about ₹0.118 per minute. This is retrospective sensitivity. Choose real penalties before evaluating new data.

**Can we claim carbon savings?** Only modeled processing kWh changed. Include idle and startup loads, metering uncertainty and time-specific grid factors before estimating emissions. No annual extrapolation follows from six jobs.

**What happens at scale?** All three 100-job direct solves reached their two-second limit locally. A validated incumbent or FIFO remains available. The hybrid also tries local improvement. Time limits exclude model construction. Use rolling horizons and explicit release constraints for larger cells.

**What would trigger a pilot?** With permission, replay timestamped job logs and interval meters for one cell. Agree on due-date, runtime and cost thresholds first. Reject any infeasible plan. Compare total billed cost, tardiness and planner overrides in shadow operation before estimating net value after integration and support costs. Keep a manual dispatch fallback.
