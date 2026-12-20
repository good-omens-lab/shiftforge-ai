import unittest
import numpy as np
from integrated import solve
from recovery import recover
from train import train, synthetic
from sensitivity import stress


class ReleaseTests(unittest.TestCase):
    def test_matrix_domain(self):
        good = np.ones((2, 1), dtype=int)
        for d, e in [(good, good.T), (good*0, good), (good*.5, good),
                     (good, good*np.nan), (good, -good)]:
            with self.assertRaises(ValueError):
                solve(d, e)

    def test_reject_invalid_frozen_plan(self):
        d = np.full((2, 1), 2)
        for bad in [(1,0,1,3), (1,1,2,4), (1,0,2,3)]:
            with self.assertRaises(ValueError):
                recover([(0,0,0,2), bad], d, d, 4, (0,4,5), 6)

    def test_group_normalization(self):
        df = synthetic()
        df['run_id'] = ['A','A ','B','C'] * 60
        with self.assertRaises(ValueError):
            train(df)

    def test_independent_calibration(self):
        for metric in train(synthetic())['metrics'].values():
            stats = metric['interval_90']
            self.assertEqual(stats['calibration_runs'], 15)
            self.assertGreater(stats['half_width'], 0)
            self.assertTrue(0 <= stats['test_run_coverage'] <= 1)

    def test_small_calibration_abstains(self):
        self.assertIsNone(train(synthetic().iloc[:12])['metrics']['duration_min']['interval_90'])

    def test_paired_sensitivity(self):
        rows = list(stress())
        for plan in ('nominal','risk'):
            values = [r['mean_total_delay'] for r in rows if r['plan']==plan]
            self.assertEqual(values[0], 0)
            self.assertEqual(values, sorted(values))
