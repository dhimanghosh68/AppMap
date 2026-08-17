import tempfile
import unittest
from pathlib import Path
from appmap.model import AppModel
from appmap.analyzers.code import analyze_path


class TestCode(unittest.TestCase):
    def test_python_functions_and_calls(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.py"
            p.write_text("def one():\n    two()\n\ndef two():\n    pass\n")
            m = AppModel("x", "x", str(p), "source")
            r = analyze_path(m, p)
            self.assertEqual(r["functions"], 2)
            self.assertTrue(any(x.kind == "calls" for x in m.relationships))

    def test_generic_source(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.js"
            p.write_text("function hello() {}\nexport function world() {}\n")
            m = AppModel("x", "x", str(p), "source")
            r = analyze_path(m, p)
            self.assertEqual(r["functions"], 2)

    def test_bad_python_becomes_unresolved(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.py"
            p.write_text("def broken(:\n")
            m = AppModel("x", "x", str(p), "source")
            analyze_path(m, p)
            self.assertTrue(any(i.status == "UNRESOLVED" for i in m.investigations.values()))


if __name__ == "__main__":
    unittest.main()


class TestCodeAnalysisRecords(unittest.TestCase):
    def test_source_analysis_creates_analysis_record(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.py"
            p.write_text(
                "def one():\n"
                "    two()\n\n"
                "def two():\n"
                "    pass\n"
            )

            m = AppModel("x", "x", str(p), "source")
            result = analyze_path(m, p)

            self.assertEqual(result["functions"], 2)
            self.assertEqual(len(m.analyses), 1)

            record = next(iter(m.analyses.values()))
            self.assertEqual(record.analyzer, "code")
            self.assertEqual(record.target, str(p.resolve()))
            self.assertEqual(record.status, "RESOLVED")
            self.assertIn("2 function(s)", record.detail)

    def test_partial_source_failure_becomes_unresolved_analysis(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)

            good = root / "good.py"
            bad = root / "bad.py"

            good.write_text(
                "def hello():\n"
                "    pass\n"
            )
            bad.write_text("def broken(:\n")

            m = AppModel("x", "x", str(root), "source")
            result = analyze_path(m, root)

            self.assertEqual(result["functions"], 1)
            self.assertEqual(len(m.analyses), 1)

            record = next(iter(m.analyses.values()))
            self.assertEqual(record.analyzer, "code")
            self.assertEqual(record.status, "UNRESOLVED")

            self.assertTrue(
                any(
                    item.status == "UNRESOLVED"
                    for item in m.investigations.values()
                )
            )


if __name__ == "__main__":
    unittest.main()
