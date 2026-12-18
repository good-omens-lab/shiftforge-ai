# ShiftForge AI

Uncertainty-aware production and energy scheduling for industrial machining facilities. Developed by Good Omens for Thermax InnoMax 2.0.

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
- `backend/`, `frontend/`, `ml/`, `data/`: planned production-oriented workstreams

See [prototype notes](prototype/README.md) and [contribution guidance](CONTRIBUTING.md).

## Team
Rahul Kumar Sahoo, Prashant Raj, Aman Kumar — equal contributors, IIT Patna.
