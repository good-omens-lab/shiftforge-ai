# Model, validation and operating limits

## Six-job experiment

Synthetic feed and path inputs and a machine index generate 600 training rows (seed 42). Two histogram gradient boosting models estimate duration and kWh for 18 job-machine pairs. Round duration up to five-minute slots. The static job set is released at zero and all three machines are available to all jobs. There are no setup times or operation chains.

Let x[j,m,t] be binary for a job starting on a machine in slot t. Let d be predicted slots and E predicted processing energy for the pair. One start per job and at most one active job per machine and slot are required. Candidate ends cannot exceed the FIFO horizon H. Sum of positive lateness beyond slot 8 cannot exceed FIFO lateness.

    c[j,m,t] = E[j,m] × sum(rate[u] for t ≤ u < t + d[j,m]) / d[j,m]
    minimize sum(c[j,m,t] × x[j,m,t])
    sum over m,t of x[j,m,t] = 1                              for each j
    sum over j,t with t ≤ u < t + d[j,m] of x[j,m,t] ≤ 1     for each m,u

Rates are ₹10/kWh in slots 2 through 5 and ₹6 elsewhere. Uniform energy allocation implies constant average power per operation. The nominal solver checks incumbents against FIFO for coverage, capacity, horizon, lateness and cost. A fallback does not establish optimality.

## Uncertainty and outages

Candidate schedules minimize cost plus a weight times summed completion slots for weights 0.1, 0.5, 1, 2 and 5. Include the nominal plan. Rank on 500 paired scenarios (seed 2027) by mean rupees plus ₹1 per total late minute. Report on 500 fresh scenarios (2028). Each pair independently gets one extra slot with probability 0.25. Delays propagate in machine order. Total kWh stays fixed, so a delay can shift energy to cheaper periods. Simulated mean cost and planned cost answer different questions.

The additional sweep uses seed 2029 and shared draws at 0%, 10%, 25% and 40%, without retraining or selecting again. At 40% the two mean total delays are 11.97 and 9.96 minutes. Both 95th percentiles reach 20 minutes.

Recovery holds started jobs fixed, rejects an outage crossing a running job and blocks the failed machine. It adds ₹5 per late slot, ₹0.50 per shifted slot and ₹0.50 per machine change to the energy objective. The displayed cost only covers electricity.

## Separate models

The five-job CP-SAT problem chooses one eligible machine and integer start minute per job. A machine cannot run overlapping intervals. Normal work obeys release times, hard deadlines and a 190-minute cap. Minimize electricity cost scaled by 60, multiplying by 361 before adding finish time to break ties. Integer tariffs and kW make this exact within the 360-minute horizon. In recovery CNC-03 fails at 50, planning resumes at 90 and JOB-01 restarts. Due dates relax. Only three remaining operations enter reported energy and cost. Comparing that subtotal with five normal jobs would mislead.

Custom orders use hours, interchangeable machines and a separate deterministic MILP. A single process lock isolates temporary power and tariff settings. Keep one worker for demonstrations. Do not expose the prototype as an authenticated multi-tenant service without request quotas, body-size limits at ingress and access control.

## Independent grouped smoke test

The training CLI generates 240 synthetic observations, splitting 80 run IDs into 60 training and 20 test runs. Encoding fits only on training data. MAE is mean absolute error. WAPE is summed absolute error divided by total absolute observations, expressed as a percentage.

| Target | Boosting MAE | Median MAE | Boosting WAPE | Median WAPE |
|---|---:|---:|---:|---:|
| Duration | 0.511 min | 2.869 min | 6.13% | 34.45% |
| Energy | 0.0437 kWh | 0.1248 kWh | 12.44% | 35.50% |

Separate interval estimators fit 45 runs. For each target, take the largest absolute error in each of 15 calibration runs and the ceil(0.9 × 16) order statistic. The resulting nominal 90% intervals have half-widths 4.483 min and 0.312 kWh. Both covered all observations in 20/20 test runs. This small example assumes exchangeability and gives wide intervals. The scheduler uses independent stress scenarios, not these intervals.

## Release checks

Run the README commands in Python 3.12. Pin direct dependencies and record the installed transitive versions. The scaling script runs three trials per size with seed 2026. The 10-, 20- and 50-job direct solves returned optimal status locally. The 100-job cases reached the time limit. These deterministic workloads use hours and cannot be compared to the six-job benchmark. Install Playwright separately for browser checks. Free hosting can sleep and introduces cold starts. The release health endpoint reports the runtime commit when available.
