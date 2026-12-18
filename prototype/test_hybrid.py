import unittest
from unittest.mock import patch
from bounded import baseline, improve, validate
from scheduler import JOBS, metrics
from hybrid import schedule


class HybridTests(unittest.TestCase):
    def test_timeout_preserves_heuristic(self):
        base = baseline(JOBS)
        with patch('hybrid.solve', return_value=(base, 1)):
            rows, name, status = schedule(JOBS)
        validate(rows, JOBS)
        self.assertEqual(status, 1)
        self.assertLessEqual(metrics(rows)['cost'], metrics(improve(base, JOBS))['cost'])
        for key in ('cost', 'makespan', 'tardiness'):
            self.assertLessEqual(metrics(rows)[key], metrics(base)[key])

    def test_real_solver(self):
        rows, name, status = schedule(JOBS)
        validate(rows, JOBS)
        self.assertIn(name, ('baseline', 'heuristic', 'milp'))
        for key in ('cost', 'makespan', 'tardiness'):
            self.assertLessEqual(metrics(rows)[key], metrics(baseline(JOBS))[key])
