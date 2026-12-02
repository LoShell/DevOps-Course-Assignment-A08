"""Persisted-state recovery over a real isolated HTTP API."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.request import urlopen

LAUNCHER = """
import sys
from pathlib import Path
import server

original = server.ThreadingHTTPServer
class ReportingServer(original):
    def __init__(self, address, handler):
        super().__init__(address, handler)
        Path(sys.argv[2]).write_text(str(self.server_address[1]))

server.ROOT = Path(sys.argv[1])
server.ThreadingHTTPServer = ReportingServer
server.serve(port=0)
"""


class Restart241250088Tests(unittest.TestCase):
    def test_pending_states_fail_and_completed_job_remains_queryable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            jobs = root / 'work/api-jobs'
            expected = {}
            for status in ['QUEUED', 'RUNNING', 'SUCCEEDED']:
                jid = 'job-restart-' + status.lower()
                state = {
                    'schema_version': 'e11e12-1',
                    'job_id': jid,
                    'status': status,
                    'idempotency_key': 'restart-' + status.lower(),
                    'request_hash': 'a' * 64,
                }
                if status == 'SUCCEEDED':
                    state['trace_id'] = 'trace-completed-fixture'
                folder = jobs / jid
                folder.mkdir(parents=True)
                (folder / 'state.json').write_text(json.dumps(state))
                expected[jid] = state

            env = dict(os.environ)
            module = str(Path(__file__).resolve().parent)
            env['PYTHONPATH'] = os.pathsep.join(
                filter(None, [module, env.get('PYTHONPATH')])
            )

            for restart in range(2):
                ready = root / f'port-{restart}.txt'
                log_path = root / f'server-{restart}.log'
                with log_path.open('w') as log:
                    process = subprocess.Popen(
                        [sys.executable, '-u', '-c', LAUNCHER,
                         str(root), str(ready)],
                        env=env, stdout=log, stderr=subprocess.STDOUT
                    )
                    try:
                        deadline = time.monotonic() + 15
                        while not ready.exists():
                            if process.poll() is not None:
                                self.fail(log_path.read_text())
                            if time.monotonic() >= deadline:
                                self.fail('Isolated API startup timed out')
                            time.sleep(0.05)
                        api = 'http://127.0.0.1:' + ready.read_text()
                        for jid, original in expected.items():
                            with urlopen(
                                api + '/v1/jobs/' + jid, timeout=5
                            ) as response:
                                self.assertEqual(response.status, 200)
                                actual = json.load(response)
                            disk = json.loads(
                                (jobs / jid / 'state.json').read_text()
                            )
                            self.assertEqual(actual, disk)
                            self.assertEqual(actual['job_id'], jid)
                            self.assertEqual(
                                actual['idempotency_key'],
                                original['idempotency_key']
                            )
                            if original['status'] == 'SUCCEEDED':
                                self.assertEqual(actual, original)
                            else:
                                self.assertEqual(actual['status'], 'FAILED')
                                self.assertEqual(
                                    actual['error']['code'],
                                    'SERVER_RESTARTED'
                                )
                            print(
                                f'API_START={restart + 1} '
                                f'{jid}: {actual["status"]}',
                                flush=True
                            )
                    finally:
                        if process.poll() is None:
                            process.terminate()
                        try:
                            process.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait()


if __name__ == '__main__':
    unittest.main()
