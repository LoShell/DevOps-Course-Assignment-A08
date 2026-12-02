"""E12 coverage: validate the B08 target profile and reject the A08 profile."""
import copy
import unittest

from verify_e12_b08_241250071 import (
    BASE,
    IMAGE,
    JOB_ID,
    TARGET,
    TARGET_NAME,
    TRACE_ID,
    validate,
)


class TestE12241250071(unittest.TestCase):
    def valid_inputs(self):
        base_actual = [
            "include/common.h",
            "include/config.h",
            "src/main.c",
        ]
        target_actual = [
            "include/common.h",
            "include/config.h",
            "include/version.h",
            "src/main.c",
        ]
        declared = ["include/common.h", "src/main.c"]
        findings = [
            {
                "type": "MISSING",
                "target": TARGET_NAME,
                "dependency": "include/config.h",
            },
            {
                "type": "MISSING",
                "target": TARGET_NAME,
                "dependency": "include/version.h",
            },
        ]
        uri = f"artifact://{JOB_ID}/incremental-check.json"

        status = {
            "status": "SUCCEEDED",
            "job_id": JOB_ID,
            "trace_id": TRACE_ID,
        }
        manifest = {
            "base_commit": BASE,
            "target_commit": TARGET,
            "trace_id": TRACE_ID,
            "execution_image_id": IMAGE,
            "artifacts": [{"uri": uri, "sha256": "a" * 64}],
        }
        documents = {
            "baseline-full/actual-graph.json": [
                {"target": TARGET_NAME, "dependency": dep}
                for dep in base_actual
            ],
            "baseline-full/declared-graph.json": [
                {"target": TARGET_NAME, "dependency": dep}
                for dep in declared
            ],
            "target-full/actual-graph.json": [
                {"target": TARGET_NAME, "dependency": dep}
                for dep in target_actual
            ],
            "target-full/declared-graph.json": [
                {"target": TARGET_NAME, "dependency": dep}
                for dep in declared
            ],
            "incremental-check.json": {
                "schema_version": "e11e12-1",
                "kind": "incremental-check",
                "commit": TARGET,
                "data": {
                    "actual": {TARGET_NAME: target_actual},
                    "declared": {TARGET_NAME: declared},
                    "findings": findings,
                },
            },
            "target-full/findings.json": {"findings": findings},
            "repair.json": {
                "data": {
                    "input_report": {"uri": uri, "sha256": "a" * 64},
                    "edits": [
                        {"target": TARGET_NAME, "dependency": "include/config.h"},
                        {"target": TARGET_NAME, "dependency": "include/version.h"},
                    ],
                }
            },
            "recheck.json": {
                "data": {"validation": {"accepted": True}, "findings": []}
            },
            "validation/program-output.json": {
                "initial": "10",
                "after_header_change": "11",
            },
            "candidate.patch": "+ include/config.h\n+ include/version.h\n",
        }
        return status, manifest, documents

    def test_b08_target_profile_is_accepted(self):
        status, manifest, documents = self.valid_inputs()
        summary = validate(status, manifest, documents)
        self.assertTrue(summary["passed"])
        self.assertEqual(summary["baseline_target"], "build/main.o")

    def test_a08_target_name_is_rejected(self):
        status, manifest, documents = self.valid_inputs()
        bad = copy.deepcopy(documents)
        bad["incremental-check.json"]["data"]["actual"] = {
            "main.o": ["config.h", "main.c"]
        }
        with self.assertRaises(AssertionError):
            validate(status, manifest, bad)


if __name__ == "__main__":
    unittest.main()
