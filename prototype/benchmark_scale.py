"""Synthetic scaling benchmark; run from prototype directory."""
import csv
import random
import sys
from time import perf_counter
from bounded import baseline, validate
from global_solver import solve
from hybrid import schedule
from scheduler import metrics


def benchmark():
    rng = random.Random(2026)
    for n in (10, 20, 50, 100):
        for trial in range(3):
            jobs = [(str(i), rng.randint(1, 4), rng.randint(3, max(16, n))) for i in range(n)]
            base = baseline(jobs)
            start = perf_counter()
            rows, status = solve(jobs, seconds=2)
            elapsed = perf_counter() - start
            validate(rows, jobs)
            b, a = metrics(base), metrics(rows)
            assert all(a[k] <= b[k] for k in ('cost', 'makespan', 'tardiness'))
            hstart = perf_counter()
            hybrid, method, hybrid_status = schedule(jobs, seconds=2)
            hybrid_elapsed = perf_counter() - hstart
            validate(hybrid, jobs)
            h = metrics(hybrid)
            assert all(h[k] <= b[k] for k in ('cost', 'makespan', 'tardiness'))
            yield dict(hybrid_seconds=round(hybrid_elapsed, 4), hybrid_method=method, hybrid_status=hybrid_status, hybrid_cost=h['cost'], hybrid_savings_pct=round(100*(b['cost']-h['cost'])/b['cost'], 3), jobs=n, trial=trial, seconds=round(elapsed, 4), solver_status=status, baseline_cost=b['cost'], optimized_cost=a['cost'], savings_pct=round(100*(b['cost']-a['cost'])/b['cost'], 3), makespan=a['makespan'], tardiness=a['tardiness'])


if __name__ == '__main__':
    rows = list(benchmark())
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
