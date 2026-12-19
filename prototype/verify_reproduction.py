"""Verify historical CI benchmark; no industrial validation implied."""
import argparse
import importlib.metadata as metadata
import json
import platform
import subprocess
import sys
from pathlib import Path

EXPECTED = {"scipy": "1.17.0", "numpy": "2.5.5", "pandas": "3.1.2", "scikit-learn": "1.10.0"}
REFERENCE = [33.6805, 30.4142]
TOLERANCE = 0.005  # INR; proposed half-cent tolerance

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="reproduction.json")
    args = parser.parse_args()
    versions = {name: metadata.version(name) for name in EXPECTED}
    environment_ok = versions == EXPECTED and sys.version_info[:2] == (3, 12)
    tests = subprocess.run([sys.executable, "-m", "unittest", "discover", "-v"],
                           cwd=Path(__file__).resolve().parent, capture_output=True, text=True)
    from integrated import predict, solve
    d, e = predict()
    schedules = solve(d, e)
    costs = [float(sum(r[4] for r in rows)) for rows in schedules]
    makespans = [5 * max(r[3] for r in rows) for rows in schedules]
    matches = all(abs(a-b) <= TOLERANCE for a,b in zip(costs, REFERENCE))
    passed = environment_ok and tests.returncode == 0 and matches and makespans == [40,40]
    report = {"synthetic": True, "python": platform.python_version(),
              "platform": platform.platform(), "dependencies": versions,
              "environment_ok": environment_ok, "test_exit_code": tests.returncode,
              "test_log": tests.stdout + tests.stderr, "costs_inr": costs,
              "reference_inr": REFERENCE, "tolerance_inr": TOLERANCE,
              "cost_match": matches, "makespans_min": makespans, "passed": passed}
    payload = json.dumps(report, indent=2)
    Path(args.output).write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0 if passed else 1

if __name__ == "__main__":
    raise SystemExit(main())
