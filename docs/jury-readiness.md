# ShiftForge AI — jury readiness

## Demonstration
1. Start the local prototype using the repository README instructions.
2. Show baseline versus optimized schedule on the same synthetic jobs and tariff.
3. Compare cost, makespan and tardiness; explain the baseline constraints.
4. Show uncertainty-aware scheduling and an outage recovery example. Explain frozen started jobs and human approval.
5. Show CI evidence and the fallback tests. Do not imply deployment or real factory validation.

## Jury questions
- Why ML plus MILP? ML estimates uncertain durations; optimization chooses feasible assignments and times. Neither alone solves both tasks.
- What if the solver times out? The global solver retains a validated baseline when no acceptable incumbent is available. This safeguard is not a universal exception handler.
- Are savings real? Current numbers are synthetic experiments, not measured industrial savings.
- How does it scale? The new benchmark measures 10, 20, 50 and 100 jobs with three seeded trials and a two-second solver limit. Results must be read from CI, not assumed. Model construction time is included in elapsed time.
- What is missing? Real plant data, multi-operation routing, industrial integration, uncertainty calibration on real observations, and operator acceptance testing.

## Round 1 gates
- Team members independently review the original-template PPTX and confirm the project.
- Confirm faculty mentor and exact portal upload requirements.
- Update presentation test count only after verifying CI logs; retain synthetic labels.
- Use the required filename GoodOmens_IITPatna.pptx. Internal combined ZIP is not an officially verified submission format.
- Do not submit without team approval.

## Proposed technical ownership (subject to team agreement)
- Rahul: optimization and constraints.
- Prashant: data and ML calibration.
- Aman: application integration and reliability testing.
All three review the code, demo and results together.
