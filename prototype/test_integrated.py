import unittest
from unittest.mock import patch
from types import SimpleNamespace
import numpy as np
from integrated import solve

class IntegratedFallbackTests(unittest.TestCase):
    def test_timeout(self):
        d=np.array([[2,3],[3,2],[1,2]])
        e=np.ones(d.shape)
        with patch('integrated.milp', return_value=SimpleNamespace(status=1,x=None)):
            base, chosen=solve(d,e)
        self.assertEqual(base,chosen)

    def test_missing_jobs(self):
        d=np.array([[2,3],[3,2],[1,2]])
        e=np.ones(d.shape)
        def invalid(c, **kwargs):
            return SimpleNamespace(status=1,x=np.zeros(len(c)))
        with patch('integrated.milp',side_effect=invalid):
            base,chosen=solve(d,e)
        self.assertEqual(base,chosen)
