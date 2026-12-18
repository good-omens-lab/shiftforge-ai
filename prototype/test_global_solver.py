"""Regression cases for cost minimization under production constraints."""
import random
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import numpy as np
from bounded import baseline, validate
from global_solver import solve
from scheduler import JOBS, metrics


class GlobalSolverTests(unittest.TestCase):
    def check_case(self, jobs):
        reference = metrics(baseline(jobs))
        rows, status = solve(jobs)
        validate(rows, jobs)
        actual = metrics(rows)
        for key in ('cost', 'makespan', 'tardiness'):
            self.assertLessEqual(actual[key], reference[key] + 1e-8, key)
        self.assertIn(status, (0, 1))

    def test_timeout_without_incumbent(self):
        with patch('global_solver.milp', return_value=SimpleNamespace(x=None, status=1)):
            rows, status = solve(JOBS)
        self.assertEqual(rows, baseline(JOBS))
        self.assertEqual(status, 1)

    def test_invalid_incumbent(self):
        def invalid(c, **kwargs):
            return SimpleNamespace(x=np.zeros(len(c)), status=1)
        with patch('global_solver.milp', side_effect=invalid):
            rows, status = solve(JOBS)
        self.assertEqual(rows, baseline(JOBS))
        self.assertEqual(status, 1)

    def test_original_jobs(self):
        self.check_case(JOBS)

    def test_single_job(self):
        self.check_case([('single', 2, 4)])

    def test_tight_deadlines(self):
        self.check_case([(str(i), 3, 2) for i in range(6)])

    def test_seeded_workloads(self):
        rng = random.Random(2026)
        for case in range(12):
            with self.subTest(case=case):
                self.check_case([(str(i), rng.randint(1, 4), rng.randint(3, 16)) for i in range(8)])


if __name__ == '__main__':
    unittest.main()
