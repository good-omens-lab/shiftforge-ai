# Round 1 release audit — 20 December 2026

## Verified by connector readback
- Main before this documentation commit: `5a9716d2ef4209391c89df41e3e511a0345b1a67`.
- [Post-merge regression run](https://github.com/good-omens-lab/shiftforge-ai/actions/runs/50517296744): test job completed successfully, including unit tests, global solver, training smoke, integrated prototype, pinned benchmark reproduction, scaling and artifact upload. This is CI evidence, not a fresh local rerun.
- Official template and submission PPT extracted text reviewed: cover and seven required content slides, no GUIDE placeholders in extracted text, 10-week feasibility and 12-week roadmap, INR 10,000 estimated budget below recommended INR 50,000. Official theme permits simulated datasets and software proof of concept. Visual layout not independently inspected.
- Existing Drive ZIP `GoodOmens_IITPatna.zip`: 746349 bytes; SHA256 `de0b362aeac9fabd7005d755e6ecf78b122259fea308ce82cab50b54ce94624c`. Below portal 45 MB limit. Internal contents and latest revision parity not verified.

## Reference evidence (synthetic only)
- Six jobs: FIFO INR 33.68 versus MILP INR 30.41 (9.7% reduction), both 40 minutes. Processing energy 4.1068 vs 3.8668 kWh.
- 500 held-out scenarios: mean tardiness 7.01 vs 5.90 minutes (15.8% reduction); all-jobs-on-time scenario fraction 21.4% vs 28.4%; mean cost INR 30.03 vs INR 30.16 (about 0.4% premium).
- Outage M2 at minute 20 for 15 minutes: J1 M2 to M3, makespan 40 to 45 minutes. Separate CP-SAT scenario is not comparable to six-job experiment.
- No measured factory savings, industrial predictive accuracy or carbon reduction. WAPE, coverage and recovery latency remain targets. Human approval required; not an equipment controller.

## Remaining gates
- Verify deployed revision and live smoke test; inspect latest browser screenshots.
- Extract and test submission ZIP, compare embedded PPT and source revision, scan for secrets, render slides and inspect visual layout.
- Confirm mentor consent and team approval; do not attribute independent validation to any individual without evidence. Assigned responsibilities may be redistributed; preserve all team members and actual contributions.
- Update package only after verification; no claim of synchronization or portal submission yet.
