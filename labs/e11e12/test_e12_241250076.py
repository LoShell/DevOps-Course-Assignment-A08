"""Record an E12 failed-job query using the real API and an isolated Store."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import uuid

from lab import commit, fixture
from pipeline import ROOT, save


# Use production request handling and an ephemeral port. The launcher only selects
# the isolated root and publishes the address once the real server has bound.
LAUNCHER = """\
from pathlib import Path
import sys
import server

class ReportingServer(server.ThreadingHTTPServer):
    def __init__(self, address, handler):
        super().__init__(address, handler)
        path = Path(sys.argv[2])
        temporary = path.with_suffix('.tmp')
        temporary.write_text(str(self.server_address[1]))
        temporary.replace(path)

server.ROOT = Path(sys.argv[1])
server.ThreadingHTTPServer = ReportingServer
server.serve(port=0)
"""


@contextmanager
def isolated_api(out):
    ready = out / 'port.txt'
    launcher = out / 'launch-service.py'
    launcher.write_text(LAUNCHER, encoding='utf-8')
    command = [sys.executable, '-u', str(launcher), str(out / 'isolated'), str(ready)]
    (out / 'server-command.txt').write_text(shlex.join(command) + '\n')
    service_path = str(ROOT / 'labs/e11e12')
    env = {**os.environ, 'PYTHONPATH': os.pathsep.join(
        filter(None, (service_path, os.environ.get('PYTHONPATH'))))}
    with (out / 'server.log').open('w') as log:
        process = subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 15
            while not ready.exists():
                if process.poll() is not None or time.monotonic() >= deadline:
                    raise RuntimeError('Isolated API failed to start; see server.log')
                time.sleep(0.05)
            yield f'http://127.0.0.1:{ready.read_text()}'
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            (out / 'server-exit.txt').write_text(f'{process.returncode}\n')


def exchange(out, name, base_url, path, *, body=None):
    method = 'POST' if body is not None else 'GET'
    data = None if body is None else json.dumps(body).encode()
    headers = {'Content-Type': 'application/json'} if body is not None else {}
    request = Request(base_url + path, data=data, headers=headers, method=method)
    save(out / f'{name}-request.json', {'method': method, 'url': request.full_url,
                                       'headers': headers, 'body': body})
    try:
        response = urlopen(request, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        raw = response.read()
        (out / f'{name}-response.json').write_bytes(raw)
        save(out / f'{name}-http.json', {'status': response.status,
                                         'headers': dict(response.headers.items())})
        return response.status, json.loads(raw)


def verify(test, out):
    project = out / 'isolated/data/project'
    fixture(project)
    base = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=project, text=True).strip()
    # A missing required configuration header fails the real E12 profile
    # check before DRAFT, so the isolated API needs no host Docker socket.
    (project / 'config.h').unlink()
    target = commit(project, 'Remove required config.h from E12 target')
    body = {'idempotency_key': f'076-negative-{uuid.uuid4().hex}',
            'input': {'mode': 'e12', 'repo': str(project), 'base': base, 'target': target}}
    with isolated_api(out) as url:
        code, health = exchange(out, 'health', url, '/health')
        test.assertEqual((code, health['status'], health['schema_version']),
                         (200, 'ok', 'e11e12-1'))
        code, accepted = exchange(out, 'submit', url, '/v1/jobs', body=body)
        test.assertEqual(code, 202, accepted)
        test.assertIn(accepted['status'], ('QUEUED', 'RUNNING'))
        job_id = accepted['job_id']
        path = f'/v1/jobs/{job_id}'
        deadline = time.monotonic() + 20
        count = 0
        while True:
            count += 1
            code, status = exchange(out, f'poll-{count:03}', url, path)
            test.assertEqual(code, 200, status)
            test.assertEqual(status['job_id'], job_id)
            if status['status'] not in ('QUEUED', 'RUNNING'):
                break
            if time.monotonic() >= deadline:
                test.fail(f'Job {job_id} did not reach a terminal state')
            time.sleep(0.1)
        test.assertEqual(status['status'], 'FAILED', status)
        test.assertEqual(status['error']['code'], 'UNSUPPORTED_PROJECT')
        test.assertIn('config.h', status['error']['message'])

        code, result = exchange(out, 'artifacts', url, path + '/artifacts')
        test.assertEqual(code, 200, result)
        for field in ('job_id', 'trace_id', 'status', 'error'):
            test.assertEqual(status[field], result[field], field)
        test.assertEqual(result['stages'], [])
        test.assertTrue(any(item['uri'] == f'artifact://{job_id}/request.json'
                            for item in result['artifacts']))
        save(out / 'gate.json', {'passed': True, 'job_id': job_id, 'trace_id': status['trace_id'],
                                'base_commit': base, 'target_commit': target,
                                'error': status['error'], 'poll_count': count})


class Student241250076E12Tests(unittest.TestCase):
    def test_api_exposes_failed_job_and_matching_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            verify(self, Path(tmp))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir()
    verify(unittest.TestCase(), args.out.resolve())
    print('E12 isolated API failure query gate passed')
