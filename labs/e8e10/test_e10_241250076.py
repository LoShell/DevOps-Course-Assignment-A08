"""E10 regression for accepted, rejected, and restored configurations."""
import tempfile
import unittest
from pathlib import Path

from e10_evidence_241250076 import personal


class Student241250076E10Tests(unittest.TestCase):
    def test_configuration_refresh_rejection_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            personal(Path(tmp))


if __name__ == '__main__':
    unittest.main()
