"""Exercise E11 configuration rejection and preserve the preceding healthy run."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest

from lab import commit, fixture
from pipeline import ROOT, save


def hashes(directory):
    return {p.relative_to(directory).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(directory.rglob('*'))
            if p.is_file() and '.git' not in p.relative_to(directory).parts}


def run_pipeline(root, name, request):
    request_path = root / f'{name}-request.json'
    out = root / name
    save(request_path, request)
    command = [sys.executable, str(ROOT / 'labs/e11e12/pipeline.py'),
               '--request', str(request_path), '--out', str(out)]
    (root / f'{name}-command.txt').write_text(shlex.join(command) + '\n')
    with (root / f'{name}-console.log').open('w') as log:
        completed = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, timeout=180)
    (root / f'{name}-exit.txt').write_text(f'{completed.returncode}\n')
    print(f'{name} pipeline exit={completed.returncode}', flush=True)
    return completed.returncode, json.loads((out / 'result.json').read_text())


def verify(test, root):
    project = root / 'project'
    fixture(project)
    base = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=project, text=True).strip()
    makefile = project / 'Makefile'
    original = makefile.read_text()
    makefile.write_text(original.replace('CFLAGS = -O0', 'CFLAGS = -O1'))
    healthy = commit(project, 'Select supported -O1 configuration')
    request = {'mode': 'e11-a', 'repo': str(project), 'base': base, 'target': healthy}

    exit_code, result = run_pipeline(root, 'healthy', request)
    test.assertEqual(exit_code, 0, result)
    test.assertEqual(result['status'], 'SUCCEEDED', result.get('error'))
    test.assertEqual((result['base_commit'], result['target_commit']), (base, healthy))
    evidence = root / 'healthy'
    inc = json.loads((evidence / 'incremental-report.json').read_text())
    test.assertEqual(inc['key']['flags'], '-O1')
    test.assertEqual(inc['refreshed'], ['main.o', 'helper.o'])
    test.assertEqual(inc['reused'], [])
    test.assertEqual(inc['actual'], {'main.o': ['config.h', 'main.c'], 'helper.o': ['helper.c']})
    test.assertEqual(inc['declared'], {'main.o': ['main.c', 'unused.h'], 'helper.o': ['helper.c']})
    test.assertEqual(inc['findings'], [
        {'type': 'MISSING', 'target': 'main.o', 'dependency': 'config.h'},
        {'type': 'REDUNDANT', 'target': 'main.o', 'dependency': 'unused.h'},
    ])
    previous = hashes(evidence)
    save(root / 'healthy-sha256-before.json', previous)

    makefile.write_text(original.replace('CFLAGS = -O0', 'CFLAGS = -O2'))
    unsupported = commit(project, 'Select unsupported -O2 configuration')
    exit_code, failure = run_pipeline(root, 'unsupported', {**request, 'target': unsupported})
    test.assertEqual(exit_code, 1, failure)
    test.assertEqual(failure['status'], 'FAILED')
    test.assertEqual(failure['target_commit'], unsupported)
    test.assertEqual(failure['error'], {'code': 'EXECUTION_FAILED', 'message': 'UNSUPPORTED_FLAGS'})
    test.assertEqual([stage['name'] for stage in failure['stages']], ['full-check'])
    test.assertFalse((root / 'unsupported/incremental-check.json').exists())
    after = hashes(evidence)
    save(root / 'healthy-sha256-after.json', after)
    test.assertEqual(previous, after)
    save(root / 'gate.json', {'passed': True, 'healthy_job_id': result['job_id'],
                            'healthy_trace_id': result['trace_id'],
                            'failed_job_id': failure['job_id'], 'failed_trace_id': failure['trace_id'],
                            'error': failure['error'], 'healthy_files_preserved': len(after)})


class Student241250076E11Tests(unittest.TestCase):
    def test_unsupported_flags_fail_without_changing_prior_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            verify(self, Path(tmp))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir()
    verify(unittest.TestCase(), args.out.resolve())
    print('E11 configuration evidence gate passed')
