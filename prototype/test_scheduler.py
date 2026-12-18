import unittest
from scheduler import JOBS, POWER, schedule, metrics, tariff
class Tests(unittest.TestCase):
    def check_schedule(self, rows):
        self.assertEqual({r[0] for r in rows},{j[0] for j in JOBS})
        self.assertEqual(len(rows),len(JOBS))
        for j,m,s,e,c,l in rows:
            _,d,due=next(x for x in JOBS if x[0]==j)
            self.assertEqual(e-s,d)
            self.assertEqual(c,POWER[m]*sum(tariff(h) for h in range(s,e)))
            self.assertEqual(l,max(0,e-due))
            self.assertTrue(0<=s<e<=24)
        for m in range(3):
            a=sorted((r[2],r[3]) for r in rows if r[1]==m)
            self.assertTrue(all(x[1]<=y[0] for x,y in zip(a,a[1:])))
    def test_fifo(self): self.check_schedule(schedule())
    def test_aware(self): self.check_schedule(schedule(True))
    def test_recovery(self):
        frozen=[r for r in schedule(True) if r[2]<3]
        rows=schedule(True,(0,3,7),frozen)
        self.check_schedule(rows)
        self.assertTrue(all(r in rows for r in frozen))
        self.assertFalse(any(r[1]==0 and r[2]<7 and r[3]>3 for r in rows))
    def test_tariff_boundary(self): self.assertEqual([tariff(h) for h in (3,4,9,10)],[6,10,10,6])
if __name__=='__main__': unittest.main()
