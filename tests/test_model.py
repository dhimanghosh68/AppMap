import tempfile
import unittest
from pathlib import Path

from appmap.model import (
    AnalysisRecord,
    AppModel,
    Evidence,
    Function,
    Relationship,
    new_id,
    stable_id,
)


class TestModel(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            m = AppModel("A", "A", "/tmp/a", "script")

            fid = new_id("F")
            m.add_function(
                Function(
                    fid,
                    "hello",
                    evidence=[Evidence("test", "ok")],
                )
            )

            m.add_relationship(
                Relationship(fid, "C1", "defined-in")
            )

            aid = new_id("A")
            m.add_analysis(
                AnalysisRecord(
                    aid,
                    "code",
                    "/tmp/a",
                    "RESOLVED",
                    "2026-01-01T00:00:00+00:00",
                    "2026-01-01T00:00:01+00:00",
                    "analysis completed",
                    [Evidence("test", "analysis evidence")],
                )
            )

            p = Path(d) / "model.json"
            m.save(p)

            r = AppModel.load(p)

            self.assertEqual(len(r.functions), 1)
            self.assertEqual(
                next(iter(r.functions.values())).name,
                "hello",
            )
            self.assertEqual(
                r.relationships[0].kind,
                "defined-in",
            )
            self.assertEqual(len(r.analyses), 1)

            analysis = next(iter(r.analyses.values()))
            self.assertEqual(analysis.analyzer, "code")
            self.assertEqual(analysis.status, "RESOLVED")
            self.assertEqual(analysis.evidence[0].detail, "analysis evidence")

    def test_analysis_record_is_preserved(self):
        m = AppModel("A", "A", "/tmp/a", "source")

        record = AnalysisRecord(
            "A1",
            "python-ast",
            "/tmp/a.py",
            "UNRESOLVED",
            "start",
            "end",
            "parse failed",
            [Evidence("parser", "syntax error", "/tmp/a.py")],
        )

        m.add_analysis(record)

        self.assertIs(m.analyses["A1"], record)
        self.assertEqual(record.status, "UNRESOLVED")
        self.assertEqual(record.evidence[0].kind, "parser")

    def test_stable_id_is_repeatable(self):
        self.assertEqual(
            stable_id("F", "a", 1),
            stable_id("F", "a", 1),
        )
        self.assertNotEqual(
            stable_id("F", "a", 1),
            stable_id("F", "a", 2),
        )


if __name__ == "__main__":
    unittest.main()
