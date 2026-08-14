import os
import tempfile
import unittest
from pathlib import Path
from appmap.model import AppModel
from appmap.runtime import run_target
from appmap.storage import logs_path, read_logs


class TestRuntime(unittest.TestCase):
    def test_success_and_log(self):
        with tempfile.TemporaryDirectory() as d:
            from appmap import storage
            storage.DEFAULT_DIR = Path(d)
            m = AppModel("x", "x", "x", "script")
            e = run_target(m, ["python3", "-c", "print('ok')"])
            self.assertEqual(e.status, "RESOLVED")
            self.assertEqual(e.exit_code, 0)
            self.assertIn("ok", e.stdout)
            self.assertTrue(read_logs("x"))

    def test_failure_logged(self):
        with tempfile.TemporaryDirectory() as d:
            from appmap import storage
            storage.DEFAULT_DIR = Path(d)
            m = AppModel("x", "x", "x", "script")
            e = run_target(m, ["python3", "-c", "import sys; print('bad', file=sys.stderr); sys.exit(3)"])
            self.assertEqual(e.status, "FAILED")
            self.assertTrue(any(i.status == "FAILED" for i in m.investigations.values()))
            self.assertTrue(any(r.get("type") == "investigation" for r in read_logs("x")))

    def test_missing_executable(self):
        with tempfile.TemporaryDirectory() as d:
            from appmap import storage
            storage.DEFAULT_DIR = Path(d)
            m = AppModel("x", "x", "x", "script")
            e = run_target(m, ["definitely-not-an-appmap-executable"])
            self.assertEqual(e.status, "FAILED")
            self.assertTrue(any(i.status == "FAILED" for i in m.investigations.values()))

    def test_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            from appmap import storage
            storage.DEFAULT_DIR = Path(d)
            m = AppModel("x", "x", "x", "script")
            e = run_target(m, ["python3", "-c", "import time; time.sleep(2)"], timeout=0.1)
            self.assertEqual(e.status, "FAILED")
            self.assertIn("timed out", e.error)


if __name__ == "__main__":
    unittest.main()
