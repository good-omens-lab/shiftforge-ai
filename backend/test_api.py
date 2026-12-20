import unittest
from unittest.mock import patch
from fastapi import HTTPException
from pydantic import ValidationError
from api import OutageInput, CustomOrder, create_response, get_schedule, configurable_recovery
from optimizer import JOBS, calculate_energy_cost, optimize_schedule


class WorkshopTests(unittest.TestCase):
    def test_overlap_rates(self):
        self.assertEqual(calculate_energy_cost(30, 120, 10), (20, 170))
        self.assertEqual(calculate_energy_cost(60, 60, 10), (10, 80))

    def test_invalid_tariff_window(self):
        for args in [(-1,10,1),(355,10,1),(0,1,-1)]:
            with self.assertRaises(ValueError):
                calculate_energy_cost(*args)

    def test_duplicate_job(self):
        with self.assertRaises(ValueError):
            optimize_schedule(190, jobs_to_schedule=JOBS[:1]*2)

    def test_infeasibility(self):
        with self.assertRaises(HTTPException) as exc:
            create_response(optimize_schedule(1), 'normal')
        self.assertEqual(exc.exception.status_code,409)

    def test_strict_payloads(self):
        with self.assertRaises(ValidationError):
            OutageInput(machine=True, start=0, duration=5)
        with self.assertRaises(ValidationError):
            CustomOrder(jobs='A,2,5', power='1,2,3', peak=8, off=5, unknown=True)

    def test_off_grid_before_solving(self):
        with patch('unified.prepare', side_effect=AssertionError):
            with self.assertRaises(HTTPException) as exc:
                configurable_recovery(OutageInput(machine=1,start=3,duration=5))
        self.assertEqual(exc.exception.status_code,422)

    def test_workshop_constraints(self):
        for mode in ('normal','recovery'):
            plan = get_schedule(mode)
            jobs = {j['id']:j for j in JOBS}
            seen = set()
            load = set()
            for row in plan['schedule']:
                job, m = jobs[row['job']], row['machine']
                self.assertNotIn(row['job'],seen)
                seen.add(row['job'])
                self.assertGreaterEqual(row['start'], job['release_time'])
                self.assertEqual(job['processing_times'][m],row['end']-row['start'])
                if mode == 'normal':
                    self.assertLessEqual(row['end'], min(job['due_time'],190))
                else:
                    self.assertGreaterEqual(row['start'],90)
                    self.assertNotEqual(m,'CNC-03')
                for t in range(row['start'],row['end']):
                    self.assertNotIn((m,t),load)
                    load.add((m,t))
            self.assertEqual(seen, set(jobs) if mode=='normal' else {'JOB-01','JOB-04','JOB-05'})
