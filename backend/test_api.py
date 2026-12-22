import unittest
import json
from unittest.mock import patch
from fastapi import HTTPException
from pydantic import ValidationError
from api import app, OutageInput, CustomOrder, create_response, get_schedule, configurable_recovery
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


async def asgi_request(method, host, path, query=b""):
    messages = []
    scope = {
        "type": "http", "asgi": {"version": "3.0", "spec_version": "2.4"},
        "http_version": "1.1", "method": method, "scheme": "https",
        "path": path, "raw_path": path.encode(), "query_string": query,
        "root_path": "", "headers": [(b"host", host.encode())],
        "client": ("127.0.0.1", 1234), "server": (host, 443),
    }

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        messages.append(message)

    await app(scope, receive, send)
    start = next(m for m in messages if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in messages
                    if m["type"] == "http.response.body")
    return start["status"], dict(start["headers"]), body


class DeploymentRoutingTests(unittest.IsolatedAsyncioTestCase):
    host = "shiftforge-team-unified.onrender.com"

    async def test_submitted_homepage_redirects_temporarily(self):
        status, headers, _ = await asgi_request("GET", self.host, "/")
        self.assertEqual(status, 307)
        self.assertEqual(headers[b"location"], b"https://shiftforge-frontend-preview.vercel.app/")
        self.assertEqual(headers[b"cache-control"], b"no-store")

    async def test_local_homepage_and_explicit_fallback_are_preserved(self):
        for host, query in [("localhost", b""), (self.host, b"direct=1")]:
            status, headers, _ = await asgi_request("GET", host, "/", query)
            self.assertEqual(status, 200)
            self.assertNotIn(b"location", headers)

    async def test_health_get_and_head_do_not_redirect(self):
        status, headers, body = await asgi_request("GET", self.host, "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["status"], "ok")
        self.assertNotIn(b"location", headers)
        status, headers, body = await asgi_request("HEAD", self.host, "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"")
        self.assertNotIn(b"location", headers)

    async def test_api_errors_are_not_redirected(self):
        status, headers, body = await asgi_request(
            "GET", self.host, "/api/schedule", b"scenario=invalid")
        self.assertEqual(status, 400)
        self.assertNotIn(b"location", headers)
