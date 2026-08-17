import unittest

from appmap.analysis import record_analysis
from appmap.model import AppModel


class TestAnalysis(unittest.TestCase):
    def test_analysis_record_is_created(self):
        model = AppModel("x", "x", "/tmp/x", "source")

        with record_analysis(model, "test", "/tmp/x") as result:
            result["detail"] = "analysis completed"
            result["evidence"] = []

        self.assertEqual(len(model.analyses), 1)

        record = next(iter(model.analyses.values()))
        self.assertEqual(record.analyzer, "test")
        self.assertEqual(record.target, "/tmp/x")
        self.assertEqual(record.status, "RESOLVED")
        self.assertEqual(record.detail, "analysis completed")
        self.assertTrue(record.started)
        self.assertTrue(record.ended)

    def test_analysis_failure_is_recorded(self):
        model = AppModel("x", "x", "/tmp/x", "source")

        with self.assertRaises(RuntimeError):
            with record_analysis(model, "test", "/tmp/x"):
                raise RuntimeError("boom")

        self.assertEqual(len(model.analyses), 1)

        record = next(iter(model.analyses.values()))
        self.assertEqual(record.status, "FAILED")
        self.assertIn("boom", record.detail)
        self.assertTrue(record.evidence)


if __name__ == "__main__":
    unittest.main()
