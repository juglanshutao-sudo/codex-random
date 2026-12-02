import json
import unittest
from pathlib import Path

from witness import analyse, RecordError

ROOT = Path(__file__).resolve().parents[1]


def record(filename="cabinet.json"):
    return json.loads((ROOT / "examples" / filename).read_text())


class MaterialGraph(unittest.TestCase):
    def test_exercise_oracle(self):
        q = analyse(record())["quires"][0]
        self.assertEqual([r["id"] for r in q["materials"]], ["1", "2", "3", "4", "5", "5.original", "6", "7"])
        self.assertEqual([(e["ends"], e["certainty"]) for e in q["relations"]], [
            (["1", "6"], "attested"), (["2", "5.original"], "attested"), (["3", "4"], "proposed")])
        self.assertEqual([(o["left"], o["right"]) for o in q["openings"]], [(str(i), str(i + 1)) for i in range(1, 6)])
        self.assertEqual(q["materials"][4]["form"], "singleton")
        self.assertEqual(q["materials"][5]["form"], "bifolium")
        self.assertEqual(q["materials"][2]["form"], "unknown")

    def test_catalogue_preserves_absence_and_unstated_pairs(self):
        q = analyse(record("jesus-qd2.json"))["quires"][0]
        self.assertEqual([r["folio"] for r in q["materials"]], ["71", None, "72", "73"])
        self.assertEqual(q["relations"], [])
        self.assertEqual(q["openings"][0], {"left":"1", "right":"3", "between":["2"]})

    def test_conflicting_attested_relation_rejected(self):
        doc = record()
        doc["quires"][0]["relations"].append({"ends":["2","4"], "certainty":"attested","sources":["bench"]})
        with self.assertRaisesRegex(RecordError, "already"):
            analyse(doc)

