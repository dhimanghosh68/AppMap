import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from appmap.model import AppModel
from appmap.analyzers.executable import identify_target, inspect_executable


class TestExecutable(unittest.TestCase):
    def test_script_detection(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "tool"
            p.write_bytes(b"#!/bin/sh\necho hi\n")
            self.assertEqual(identify_target(p), "script")

    def test_inspection_records_component(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "tool"
            p.write_bytes(b"#!/bin/sh\necho hello\n")
            m = AppModel("x", "x", str(p), "script")
            result = inspect_executable(m, p)
            self.assertEqual(result["type"], "script")
            self.assertTrue(m.components)

    def test_symbolless_elf_is_unresolved(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "tool"
            p.write_bytes(b"\x7fELF" + b"\x00" * 64)

            m = AppModel("x", "x", str(p), "ELF executable")

            with patch(
                "appmap.analyzers.executable._tool",
                side_effect=lambda model, name, args, target, timeout=10.0: (
                    "" if name == "nm" else ""
                ),
            ):
                inspect_executable(m, p)

            self.assertEqual(len(m.functions), 0)
            self.assertTrue(m.investigations)

            unresolved = [
                item
                for item in m.investigations.values()
                if item.status == "UNRESOLVED"
            ]

            self.assertEqual(len(unresolved), 1)
            self.assertEqual(
                unresolved[0].title,
                "Function identity unavailable",
            )
            self.assertEqual(
                m.components[next(iter(m.components))].status,
                "UNRESOLVED",
            )


if __name__ == "__main__":
    unittest.main()


class TestExecutableDiagnostics(unittest.TestCase):
    def test_unknown_target_records_investigation(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "unknown.bin"
            p.write_bytes(b"not-a-known-format")

            m = AppModel("x", "x", str(p), "unknown")
            inspect_executable(m, p)

            self.assertTrue(m.components)
            self.assertIn("executable", m.metadata)

    def test_elf_analysis_never_requires_function_identity(self):
        echo = Path("/bin/echo")

        if not echo.exists():
            self.skipTest("/bin/echo unavailable")

        m = AppModel(
            "echo",
            "echo",
            str(echo),
            "ELF executable",
        )

        inspect_executable(m, echo)

        self.assertTrue(m.components)
        self.assertIn("executable", m.metadata)


if __name__ == "__main__":
    unittest.main()
