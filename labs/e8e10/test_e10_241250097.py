"""E10 241250097: declaration removal with cached actual graph."""
import tempfile
import unittest
from pathlib import Path

from lab import fixture, scan, commit


class E10DeclarationRollback097(unittest.TestCase):
    def test_macro_declaration_removal_reuses_graph_updates_findings(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "sample"
            fixture(project, "macro")
            makefile = project / "Makefile"

            # Initial state: config.h is declared, unused.h is redundant.
            original = "DEPS = main.c unused.h\n"
            text = makefile.read_text()
            self.assertEqual(text.count(original), 1)
            makefile.write_text(
                text.replace(original, "DEPS = main.c unused.h config.h\n")
            )
            base_commit = commit(project, "097: prepare macro declarations")
            previous = scan(project)

            expected_actual = {
                "main.o": ["config.h", "main.c"],
                "helper.o": ["helper.c"],
            }
            self.assertEqual(previous["commit"], base_commit)
            self.assertEqual(previous["actual"], expected_actual)
            self.assertEqual(previous["declared"], {
                "main.o": ["config.h", "main.c", "unused.h"],
                "helper.o": ["helper.c"],
            })
            self.assertEqual(previous["findings"], [{
                "type": "REDUNDANT",
                "target": "main.o",
                "dependency": "unused.h",
            }])

            # Change only declarations: remove config.h and unused.h.
            before = "DEPS = main.c unused.h config.h\n"
            text = makefile.read_text()
            self.assertEqual(text.count(before), 1)
            makefile.write_text(text.replace(before, "DEPS = main.c\n"))
            target_commit = commit(project, "097: remove macro declarations")

            incremental = scan(project, previous)
            full = scan(project)

            for key in ("actual", "declared", "findings"):
                self.assertEqual(incremental[key], full[key], key)

            self.assertNotEqual(base_commit, target_commit)
            self.assertEqual(incremental["commit"], target_commit)
            self.assertEqual(full["commit"], target_commit)
            self.assertEqual(incremental["key"], previous["key"])
            self.assertEqual(incremental["actual"], expected_actual)
            self.assertEqual(incremental["declared"], {
                "main.o": ["main.c"],
                "helper.o": ["helper.c"],
            })
            self.assertEqual(incremental["findings"], [{
                "type": "MISSING",
                "target": "main.o",
                "dependency": "config.h",
            }])
            self.assertCountEqual(
                incremental["reused"], ["main.o", "helper.o"]
            )
            self.assertEqual(incremental["refreshed"], [])
            self.assertEqual(
                incremental["added"], [["MISSING", "main.o", "config.h"]]
            )
            self.assertEqual(
                incremental["resolved"], [["REDUNDANT", "main.o", "unused.h"]]
            )


if __name__ == "__main__":
    unittest.main()
