"""E11 coverage: real indirect-header integration and stale-report rejection."""
import json
import tempfile
import unittest
from pathlib import Path

from lab import commit, fixture, run
from pipeline import Failure, check_envelope, execute


class TestE11241250071(unittest.TestCase):
    def test_indirect_include_updates_real_graph_and_rejects_stale_report(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / "project"
            fixture(repo)

            base = run(["git", "rev-parse", "HEAD"], repo).strip()

            (repo / "config.h").write_text(
                '#include "extra.h"\n#define VALUE 1\n',
                encoding="utf-8",
            )
            target = commit(repo, "C1 indirect config include")

            out = root / "e11-output"
            request = {
                "mode": "e11-a",
                "repo": str(repo),
                "base": base,
                "target": target,
            }
            result = execute(request, out, job_id="job-e11-241250071")

            self.assertEqual(result["status"], "SUCCEEDED")
            self.assertEqual(result["base_commit"], base)
            self.assertEqual(result["target_commit"], target)

            incremental = json.loads(
                (out / "incremental-check.json").read_text(encoding="utf-8")
            )
            report = incremental["data"]

            self.assertEqual(
                report["actual"]["main.o"],
                ["config.h", "extra.h", "main.c"],
            )
            self.assertEqual(
                report["added"],
                [["MISSING", "main.o", "extra.h"]],
            )
            self.assertEqual(
                set(report["refreshed"]),
                {"main.o", "helper.o"},
            )
            self.assertEqual(report["reused"], [])

            edges = json.loads(
                (out / "target-full" / "actual-graph.json").read_text(
                    encoding="utf-8"
                )
            )
            dependencies = {
                edge["dependency"]
                for edge in edges
                if edge["target"] == "main.o"
            }
            self.assertEqual(
                dependencies,
                {"config.h", "extra.h", "main.c"},
            )

            trace_text = "\n".join(
                path.read_text(encoding="utf-8", errors="replace")
                for path in sorted((out / "target-full" / "trace").glob("t.*"))
            )
            self.assertIn('"extra.h"', trace_text)

            with self.assertRaisesRegex(Failure, "another commit"):
                check_envelope(incremental, base, "incremental-check")


if __name__ == "__main__":
    unittest.main()
