"""E10 coverage: an indirect local header include invalidates cached results."""
import tempfile
import unittest
from pathlib import Path

from lab import commit, fixture, scan


class TestE10241250071(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name) / "project"
        fixture(self.project)

    def tearDown(self):
        self.temp.cleanup()

    def test_indirect_include_refreshes_cache_and_adds_exact_missing_edge(self):
        baseline = scan(self.project)

        config = self.project / "config.h"
        config.write_text(
            '#include "extra.h"\n#define VALUE 1\n',
            encoding="utf-8",
        )
        commit(self.project, "C1 indirect include")

        incremental = scan(self.project, baseline)
        full = scan(self.project)

        self.assertEqual(
            incremental["actual"]["main.o"],
            ["config.h", "extra.h", "main.c"],
        )
        self.assertEqual(
            incremental["added"],
            [["MISSING", "main.o", "extra.h"]],
        )
        self.assertEqual(
            set(incremental["refreshed"]),
            {"main.o", "helper.o"},
        )
        self.assertEqual(incremental["reused"], [])

        for field in ["actual", "declared", "findings"]:
            self.assertEqual(incremental[field], full[field])


if __name__ == "__main__":
    unittest.main()
