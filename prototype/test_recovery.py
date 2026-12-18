import unittest
import numpy as np
from recovery import recover

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.d=np.array([[2,2],[2,2],[2,2]])
        self.e=np.ones((3,2))
        self.original=[(0,0,0,2,6.,0),(1,0,2,4,10.,0),(2,1,2,4,10.,0)]
    def test_outage_and_frozen(self):
        out=recover(self.original,self.d,self.e,2,(0,2,6),8)
        self.assertIn(self.original[0],out)
        self.assertEqual(sorted(r[0] for r in out),[0,1,2])
        self.assertFalse(any(k==0 and s<6 and b>2 for j,k,s,b,*_ in out))
        self.assertTrue(all(r[2]>=2 for r in out if r[0]!=0))
    def test_running_interruption_rejected(self):
        with self.assertRaises(ValueError):
            recover(self.original,self.d,self.e,1,(0,1,3),8)
    def test_infeasible_horizon(self):
        with self.assertRaises((ValueError,RuntimeError)):
            recover(self.original,self.d,self.e,2,(0,2,4),4)
    def test_invalid_outage(self):
        with self.assertRaises(ValueError):
            recover(self.original,self.d,self.e,2,(0,1,4),8)
if __name__=="__main__": unittest.main()
