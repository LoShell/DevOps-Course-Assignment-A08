"""E10 personal case: remove an indirect include and delete its header."""
import copy
import tempfile
import unittest
from pathlib import Path

from lab import fixture, scan, commit


class E10Student241250088Tests(unittest.TestCase):
    def test_deleted_indirect_header_invalidates_old_graph(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'project'
            fixture(p)
            (p / 'bridge.h').write_text('#include "extra.h"\n')
            (p / 'helper.c').write_text(
                '#include "bridge.h"\nint helper(void){return 0;}\n'
            )
            commit(p, 'Personal baseline with indirect header')
            baseline = scan(p)
            original = copy.deepcopy(baseline)
            self.assertEqual(baseline['actual'], {
                'main.o': ['config.h', 'main.c'],
                'helper.o': ['bridge.h', 'extra.h', 'helper.c'],
            })
            expected_before = {
                ('MISSING', 'main.o', 'config.h'),
                ('REDUNDANT', 'main.o', 'unused.h'),
                ('MISSING', 'helper.o', 'bridge.h'),
                ('MISSING', 'helper.o', 'extra.h'),
            }
            norm = lambda fs: {
                (f['type'], f['target'], f['dependency']) for f in fs
            }
            self.assertEqual(norm(baseline['findings']), expected_before)

            (p / 'bridge.h').write_text('/* extra.h no longer needed */\n')
            (p / 'extra.h').unlink()
            target = commit(p, 'Remove indirect include and delete extra.h')
            inc = scan(p, baseline)
            full = scan(p)

            self.assertEqual(inc['actual'], {
                'main.o': ['config.h', 'main.c'],
                'helper.o': ['bridge.h', 'helper.c'],
            })
            self.assertEqual(inc['declared'], {
                'main.o': ['main.c', 'unused.h'],
                'helper.o': ['helper.c'],
            })
            self.assertEqual(
                norm(inc['findings']),
                expected_before - {('MISSING', 'helper.o', 'extra.h')}
            )
            self.assertEqual(inc['added'], [])
            self.assertEqual(
                inc['resolved'], [['MISSING', 'helper.o', 'extra.h']]
            )
            self.assertEqual(inc['reused'], [])
            self.assertEqual(inc['refreshed'], ['main.o', 'helper.o'])
            self.assertNotEqual(inc['key'], baseline['key'])
            self.assertEqual(inc['commit'], target)
            self.assertFalse((p / 'extra.h').exists())
            for key in ['actual', 'declared', 'findings', 'commit']:
                self.assertEqual(inc[key], full[key], key)
            self.assertEqual(baseline, original)


if __name__ == '__main__':
    unittest.main()
