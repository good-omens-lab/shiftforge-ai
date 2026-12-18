"""Portfolio scheduler; preserves baseline productivity constraints."""
from bounded import baseline, improve, validate
from global_solver import solve
from scheduler import metrics


def schedule(jobs, seconds=2):
    base = baseline(jobs)
    validate(base, jobs)
    b = metrics(base)
    candidates = [('baseline', base)]
    heuristic = improve(base, jobs)
    exact, status = solve(jobs, seconds=seconds)
    for name, rows in [('heuristic', heuristic), ('milp', exact)]:
        validate(rows, jobs)
        m = metrics(rows)
        if all(m[k] <= b[k] for k in ('cost', 'makespan', 'tardiness')):
            candidates.append((name, rows))
    name, rows = min(candidates, key=lambda item: tuple(metrics(item[1])[k] for k in ('cost', 'tardiness', 'makespan')))
    return rows, name, status
