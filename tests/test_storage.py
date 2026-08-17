import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from appmap.storage import append_log, read_logs, list_projects


class TestStorage(unittest.TestCase):
    def test_append_and_read_log(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)

            with patch("appmap.storage.DEFAULT_DIR", home):
                append_log("sample", {
                    "type": "execution",
                    "id": "E1",
                    "status": "FAILED",
                })

                records = read_logs("sample")

            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["id"], "E1")
            self.assertEqual(records[0]["status"], "FAILED")

    def test_malformed_json_line_becomes_unknown_record(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            project = home / "sample"
            project.mkdir()

            (project / "logs.jsonl").write_text(
                '{"type":"execution","id":"E1","status":"RESOLVED"}\n'
                'THIS IS NOT JSON\n'
                '{"type":"investigation","id":"U1","status":"UNKNOWN"}\n',
                encoding="utf-8",
            )

            with patch("appmap.storage.DEFAULT_DIR", home):
                records = read_logs("sample")

            self.assertEqual(len(records), 3)
            self.assertEqual(records[0]["id"], "E1")
            self.assertEqual(records[1]["status"], "UNKNOWN")
            self.assertIn("detail", records[1])
            self.assertEqual(records[2]["id"], "U1")

    def test_empty_log_file(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            project = home / "sample"
            project.mkdir()
            (project / "logs.jsonl").write_text("", encoding="utf-8")

            with patch("appmap.storage.DEFAULT_DIR", home):
                self.assertEqual(read_logs("sample"), [])

    def test_missing_log_file(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)

            with patch("appmap.storage.DEFAULT_DIR", home):
                self.assertEqual(read_logs("missing"), [])

    def test_list_projects_only_returns_models(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)

            (home / "valid").mkdir()
            (home / "valid" / "model.json").write_text(
                json.dumps({"name": "valid"}),
                encoding="utf-8",
            )

            (home / "logs-only").mkdir()
            (home / "logs-only" / "logs.jsonl").write_text(
                '{"status":"FAILED"}\n',
                encoding="utf-8",
            )

            (home / "file.txt").write_text("not a project", encoding="utf-8")

            with patch("appmap.storage.DEFAULT_DIR", home):
                projects = list_projects()

            self.assertEqual(projects, ["valid"])


if __name__ == "__main__":
    unittest.main()
