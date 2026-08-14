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
