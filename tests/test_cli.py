import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]


class TestCLI(unittest.TestCase):
    def test_help(self):
        p = subprocess.run([sys.executable, "-m", "appmap.cli", "--help"], cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(p.returncode, 0)
        self.assertIn("Application capability", p.stdout)

    def test_analyze_and_show(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "sample.py"
            target.write_text("def hello():\n    return 1\n")
            env = os.environ.copy()
            env["HOME"] = d
            p = subprocess.run([sys.executable, "-m", "appmap.cli", "analyze", str(target), "--no-ui"], cwd=ROOT, text=True, capture_output=True, env=env)
            self.assertEqual(p.returncode, 0, p.stderr)
            p2 = subprocess.run([sys.executable, "-m", "appmap.cli", "show", "sample"], cwd=ROOT, text=True, capture_output=True, env=env)
            self.assertEqual(p2.returncode, 0, p2.stderr)
            self.assertIn("hello", p2.stdout)


if __name__ == "__main__":
    unittest.main()
