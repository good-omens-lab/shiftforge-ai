# Validation evidence — 18 December 2026

Source: [GitHub Actions run 50316868770](https://github.com/good-omens-lab/shiftforge-ai/actions/runs/50316868770), commit `0dc8d3f51f8a3f3c8b86a78aab4a780697288480`, job 155209118576.

## Verified results
- 11 tests passed: 4 scheduler, 4 recovery, 3 HTTP integration.
- Test suite elapsed time: 0.806 seconds on this runner (not a recovery latency benchmark).
- HTTP GET dashboard and POST recovery/invalid-input tests passed on loopback.
- Global solver, ML smoke test and integrated script exited successfully.
- Synthetic ML smoke test used 60 test rows.

## Interpretation
These checks demonstrate executable prototype behavior on synthetic inputs, not production readiness, industrial accuracy, security certification, or measured energy savings. HTTP integration is tested locally, not certified for deployment. The original presentation should retain these distinctions.

## Remaining gates
Independent benchmark reproduction with explicit units and baseline definitions; real-data validation; dependency reproducibility; original Thermax layout comparison; team approval.
