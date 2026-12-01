"""097: real dynamic reports plus deterministic version counterexamples."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

import pipeline

path=pipeline.ROOT/'E11/verify_report_versions_241250097.py'
spec=importlib.util.spec_from_file_location('audit_e11_097',path)
audit_module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_module)


class ReportVersion097(unittest.TestCase):
    def test_real_reports_and_consumer_rejections(self):
        with tempfile.TemporaryDirectory() as tmp:
            gate=audit_module.audit(Path(tmp)/'audit')
            self.assertTrue(gate['passed'],gate['outcomes'])
            self.assertEqual(gate['cases'],11)
            self.assertEqual(gate['downstream_patch_guard'],'STALE_REPORT')


if __name__=='__main__':
    unittest.main()
