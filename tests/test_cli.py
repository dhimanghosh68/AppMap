import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]


def run_cli(*args, env=None):
    return subprocess.run(
        [sys.executable, "-m", "appmap.cli", *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        env=env,
    )


class TestCLI(unittest.TestCase):
    def make_env(self, home):
        env = os.environ.copy()
        env["HOME"] = str(home)
        return env

    def analyze_sample(self, home):
        target = home / "sample.py"
        target.write_text(
            "def hello():\n"
            "    return 1\n"
            "\n"
            "def goodbye():\n"
            "    return hello()\n"
        )

        result = run_cli(
            "analyze",
            str(target),
            "--no-ui",
            env=self.make_env(home),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return target

    def test_help(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Application capability", result.stdout)

    def test_analyze_and_show(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            self.analyze_sample(home)

            result = run_cli("show", "sample", env=self.make_env(home))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("hello", result.stdout)
            self.assertIn("goodbye", result.stdout)

    def test_functions(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            self.analyze_sample(home)

            result = run_cli("functions", "sample", env=self.make_env(home))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("hello", result.stdout)
            self.assertIn("goodbye", result.stdout)

    def test_run_success_and_executions(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            self.analyze_sample(home)

            result = run_cli(
                "run",
                "sample",
                "python -c \"print('appmap-success')\"",
                env=self.make_env(home),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("RESOLVED", result.stdout)
            self.assertIn("appmap-success", result.stdout)

            result = run_cli(
                "executions",
                "sample",
                env=self.make_env(home),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("RESOLVED", result.stdout)

    def test_run_failure_and_investigations_logs(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            self.analyze_sample(home)

            result = run_cli(
                "run",
                "sample",
                "python -c \"import sys; print('failure', file=sys.stderr); sys.exit(7)\"",
                env=self.make_env(home),
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("FAILED", result.stdout)
            self.assertIn("failure", result.stdout)

            result = run_cli(
                "logs",
                "sample",
                "--status",
                "FAILED",
                env=self.make_env(home),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('"status": "FAILED"', result.stdout)

            lines = [line for line in result.stdout.splitlines() if line.strip()]
            self.assertTrue(lines)

            record = json.loads(lines[-1])
            execution_id = record["id"]

            result = run_cli(
                "log",
                "sample",
                execution_id,
                env=self.make_env(home),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(execution_id, result.stdout)
            self.assertIn("FAILED", result.stdout)

    def test_logs_type_filter(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            self.analyze_sample(home)

            result = run_cli(
                "logs",
                "sample",
                "--type",
                "investigation",
                env=self.make_env(home),
            )
            self.assertEqual(result.returncode, 0, result.stderr)

            for line in result.stdout.splitlines():
                if line.strip():
                    self.assertEqual(json.loads(line)["type"], "investigation")

    def test_list(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            self.analyze_sample(home)

            result = run_cli("list", env=self.make_env(home))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("sample", result.stdout)

    def test_diff(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            target = self.analyze_sample(home)

            target.write_text(
                "def hello():\n"
                "    return 2\n"
                "\n"
                "def new_function():\n"
                "    return 3\n"
            )

            result = run_cli(
                "analyze",
                str(target),
                "--name",
                "sample-new",
                "--no-ui",
                env=self.make_env(home),
            )
            self.assertEqual(result.returncode, 0, result.stderr)

            result = run_cli(
                "diff",
                "sample",
                "sample-new",
                env=self.make_env(home),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("--- sample", result.stdout)
            self.assertIn("+++ sample-new", result.stdout)

    def test_visualize(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            self.analyze_sample(home)

            output = home / "map.html"

            result = run_cli(
                "visualize",
                "sample",
                "--output",
                str(output),
                env=self.make_env(home),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(output.exists())
            self.assertIn("Visual map:", result.stdout)

            html = output.read_text()
            self.assertIn("<html", html.lower())

    def test_missing_target_creates_unknown_investigation(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            target = home / "does-not-exist"

            result = run_cli(
                "analyze",
                str(target),
                "--no-ui",
                env=self.make_env(home),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Investigations:", result.stdout)

            result = run_cli(
                "investigations",
                "does-not-exist",
                "--status",
                "UNKNOWN",
                env=self.make_env(home),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("UNKNOWN", result.stdout)


if __name__ == "__main__":
    unittest.main()
