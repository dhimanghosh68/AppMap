import tempfile
import unittest
from pathlib import Path
from appmap.model import AppModel, Function, new_id
from appmap.visualize import render_terminal, render_html


class TestVisualize(unittest.TestCase):
    def test_terminal_and_html(self):
        with tempfile.TemporaryDirectory() as d:
            m = AppModel("x", "x", "/tmp/x", "source")
            m.add_function(Function(new_id("F"), "hello"))
            text = render_terminal(m)
            self.assertIn("hello", text)
            output = render_html(m, Path(d) / "map.html")
            self.assertTrue(output.exists())
            self.assertIn("AppMap", output.read_text())


if __name__ == "__main__":
    unittest.main()
