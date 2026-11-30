"""E11-A: declaration-only target using a real BuildChecker baseline."""
import json
import tempfile
import unittest
from pathlib import Path

import pipeline
from lab import fixture, commit


class Student241250088IntegrationTests(unittest.TestCase):
    def test_declaration_repair_reuses_real_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / 'project'
            fixture(project)
            base = pipeline.command(
                ['git', 'rev-parse', 'HEAD'], project, root / 'base.log'
            )
            makefile = project / 'Makefile'
            makefile.write_text(makefile.read_text().replace(
                'main.c unused.h', 'main.c unused.h config.h'
            ))
            target = commit(project, 'Declare config.h without source changes')
            out = root / 'evidence'
            result = pipeline.execute({
                'mode': 'e11-a', 'repo': str(project),
                'base': base, 'target': target
            }, out)
            self.assertEqual(result['status'], 'SUCCEEDED', result.get('error'))

            load = lambda name: json.loads((out / name).read_text())
            cache = load('baseline-cache.json')
            inc = load('incremental-report.json')
            self.assertEqual(cache['actual'], {
                'main.o': ['config.h', 'main.c'],
                'helper.o': ['helper.c']
            })
            self.assertEqual(inc['actual'], cache['actual'])
            self.assertEqual(inc['declared'], {
                'main.o': ['config.h', 'main.c', 'unused.h'],
                'helper.o': ['helper.c']
            })
            self.assertEqual(inc['reused'], ['main.o', 'helper.o'])
            self.assertEqual(inc['refreshed'], [])
            self.assertEqual(inc['added'], [])
            self.assertEqual(inc['resolved'],
                             [['MISSING', 'main.o', 'config.h']])
            expected = [('REDUNDANT', 'main.o', 'unused.h')]
            self.assertEqual(pipeline.normalized(inc['findings']), expected)
            self.assertEqual(pipeline.normalized(
                load('target-full/findings.json')['findings']), expected)

            full = load('full-check.json')
            incremental = load('incremental-check.json')
            pipeline.check_envelope(full, base, 'full-check')
            pipeline.check_envelope(incremental, target, 'incremental-check')
            self.assertEqual(full['job_id'], incremental['job_id'])
            self.assertEqual(full['trace_id'], incremental['trace_id'])
            with self.assertRaises(pipeline.Failure) as rejected:
                pipeline.check_envelope(incremental, base, 'incremental-check')
            self.assertEqual(rejected.exception.code, 'STALE_REPORT')


if __name__ == '__main__':
    unittest.main()
