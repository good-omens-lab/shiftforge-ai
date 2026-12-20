import unittest
import numpy as np
from train import train, synthetic, TARGETS

class TrainingValidationTests(unittest.TestCase):
    def test_grouped_metrics(self):
        df = synthetic()
        r = train(df)
        self.assertEqual(r['train_rows']+r['test_rows'],len(df))
        self.assertEqual(r['train_runs']+r['test_runs'],df.run_id.nunique())
        for t in TARGETS:
            for key in ('mae','baseline_mae','wape_pct','baseline_wape_pct'):
                self.assertTrue(np.isfinite(r['metrics'][t][key]))
                self.assertGreaterEqual(r['metrics'][t][key],0)
    def test_missing_column(self):
        with self.assertRaisesRegex(ValueError,'Missing columns'):
            train(synthetic().drop(columns=['energy_kwh']))
    def test_invalid_measurements(self):
        for v in (np.inf, -1, 0, np.nan):
            with self.subTest(value=v):
                df=synthetic()
                df.loc[0,'duration_min']=v
                with self.assertRaises(ValueError):
                    train(df)
    def test_too_few_groups(self):
        df=synthetic()
        df['run_id']=0
        with self.assertRaisesRegex(ValueError,'four distinct'):
            train(df)
