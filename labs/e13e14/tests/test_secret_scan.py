"""Keep the manual exemption narrow and runtime probes detectable."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from scripts import secret_scan
from labs.e13e14 import scan_runtime_logs


class SecretScanTests(unittest.TestCase):
    def test_manual_fixture_only(self):
        value = "sk-" + "demo1234567890abcdefghijk"
        line = "printf " + chr(39) + 'api_key = "' + value + '"' + chr(39) + " > work/e13-c6/probe.log"
        path = "course-support/e13e14/manuals/01_E13交叉测试与门禁.md"
        self.assertEqual(secret_scan.scan_text(line, path), [])
        history = "diff --git a/" + path + " b/" + path + "\n+" + line
        self.assertEqual(secret_scan.scan_text(history, "git-history"), [])
        self.assertTrue(secret_scan.scan_text(line, "other.md"))
        self.assertTrue(secret_scan.scan_text(line.replace(value, value + "Z"), path))
        with tempfile.TemporaryDirectory() as folder:
            probe = Path(folder) / "probe.log"
            probe.write_text(line, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(scan_runtime_logs.main([str(probe)]), 1)
