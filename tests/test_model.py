import tempfile
import unittest
from pathlib import Path
from appmap.model import AppModel, Function, Evidence, Relationship, new_id


class TestModel(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            m = AppModel("A", "A", "/tmp/a", "script")
            fid = new_id("F")
            m.add_function(Function(fid, "hello", evidence=[Evidence("test", "ok")]))
            m.add_relationship(Relationship(fid, "C1", "defined-in"))
            p = Path(d) / "model.json"
            m.save(p)
            r = AppModel.load(p)
            self.assertEqual(len(r.functions), 1)
            self.assertEqual(next(iter(r.functions.values())).name, "hello")
            self.assertEqual(r.relationships[0].kind, "defined-in")

    def test_stable_id_is_repeatable(self):
        from appmap.model import stable_id
        self.assertEqual(stable_id("F", "a", 1), stable_id("F", "a", 1))
        self.assertNotEqual(stable_id("F", "a", 1), stable_id("F", "a", 2))


if __name__ == "__main__":
    unittest.main()
