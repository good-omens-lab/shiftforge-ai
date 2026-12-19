import threading
import json
import unittest
from http.server import HTTPServer
from urllib.request import urlopen
from urllib.parse import urlencode
from unified import Handler, prepare


class UnifiedHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(('127.0.0.1', 0), Handler)
        cls.url = 'http://127.0.0.1:%d/' % cls.server.server_port
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join(timeout=5)
        cls.server.server_close()

    def test_dashboard(self):
        with urlopen(self.url, timeout=120) as response:
            self.assertEqual(response.status, 200)
            body = response.read().decode()
        for heading in ('ML prediction', 'Nominal schedule', 'Risk-aware schedule', 'Simulate outage'):
            self.assertIn(heading, body)

    def test_benchmark_api(self):
        with urlopen(self.url+"api/v1/benchmark", timeout=120) as response:
            self.assertEqual(response.status,200)
            data=json.load(response)
        self.assertTrue(data["synthetic"])
        self.assertEqual(data["holdout"]["scenarios"],500)
        for name in ("fifo","nominal","risk_aware"):
            rows=data["schedules"][name]["jobs"]
            self.assertEqual(len(rows),6)
            self.assertEqual(len({r["job"] for r in rows}),6)
            self.assertTrue(all(r["end_min"]>r["start_min"] for r in rows))
        self.assertLess(data["schedules"]["nominal"]["metrics"]["cost_inr"],data["schedules"]["fifo"]["metrics"]["cost_inr"])

    def test_invalid_outage(self):
        payload = urlencode({'machine': 0, 'start': 0, 'duration': 15}).encode()
        with urlopen(self.url, data=payload, timeout=120) as response:
            body = response.read().decode()
        self.assertIn('Use valid machine', body)
        self.assertNotIn('<h2>Recovered schedule</h2>', body)

    def test_default_recovery(self):
        _, _, _, _, chosen, _, _ = prepare()
        target = max(chosen, key=lambda r: r[2])
        payload = urlencode({'machine': target[1]+1, 'start': target[2]*5, 'duration': 15}).encode()
        with urlopen(self.url, data=payload, timeout=120) as response:
            body = response.read().decode()
        self.assertIn('<h2>Recovered schedule</h2>', body)
        self.assertIn('Before outage', body)
        self.assertIn('After recovery', body)


if __name__ == '__main__':
    unittest.main()
