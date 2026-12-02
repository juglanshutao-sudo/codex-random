import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unicodedata import normalize

from clerk import load_edits, load_model, segment, validated_edits
from core import active_candidates, dump, evaluate, fit, identity, read_documents, source_hash
from study_extension import compare

ROOT = Path(__file__).resolve().parent


class RevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train = read_documents(ROOT / "data/train.jsonl")
        cls.base = load_model(ROOT / "examples/model.json")
        cls.extended = load_model(ROOT / "examples/model-v3.json")

    def test_nfc_nfd_copies_in_both_directions(self):
        doc = next(d for d in self.train if d["id"] == "GUM_court_property")
        forms = []
        for form in ("NFC", "NFD"):
            text = normalize(form, doc["text"])
            ends = [len(normalize(form, doc["text"][:e])) for e in doc["ends"]]
            forms.append({"id": form, "text": text, "ends": ends})
        self.assertNotEqual(source_hash(forms[0]["text"]), source_hash(forms[1]["text"]))
        self.assertEqual(identity(forms[0]["text"]), identity(forms[1]["text"]))
        for a,b in (forms, list(reversed(forms))):
            model = fit([a])
            with self.assertRaisesRegex(ValueError, "used in training"):
                evaluate(model, [b])
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"duplicates"
            path.write_text("".join(json.dumps(d) + "\n" for d in forms))
            with self.assertRaisesRegex(ValueError, "duplicate document"):
                read_documents(path)
        with self.assertRaisesRegex(ValueError, "conflicting training document"):
            fit([forms[0]], [{"id": "third", "text": forms[1]["text"], "labels": {}}])
        original = forms[1]["text"]
        report = segment(self.extended, "raw", original, None)
        self.assertEqual(report["sha256"], source_hash(original))
        self.assertEqual(report["source_length"], len(original))
        self.assertEqual("".join(row["text"] for row in report["segments"]), original)

    def test_legacy_can_infer_and_requires_retraining_before_scoring(self):
        legacy = dict(self.base, schema="period-clerk.logistic.v1")
        del legacy["identity_scheme"]
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"legacy"
            path.write_text(dump(legacy))
            loaded = load_model(path)
        text = "Mr. M said so. Yes."
        self.assertEqual(segment(loaded, "sample", text, None), segment(self.base, "sample", text, None))
        with self.assertRaisesRegex(ValueError, "retrain"):
            evaluate(loaded, [{"id":"new","text":"Hello. Bye.","ends":[6,11]}])

    def test_structure_training_and_artifacts(self):
        self.assertEqual(dump(fit(self.train)), (ROOT/"examples/model-v3.json").read_text())
        self.assertEqual(self.base["weights"], self.extended["weights"])
        for field,name in (("development_original_test","holdout"),("independent_official_dev","independent")):
            raw = json.loads((ROOT/"evidence/v3.json").read_text())[field]
            self.assertEqual(raw, compare(self.base, self.extended, read_documents(ROOT/f"data/{name}.jsonl")))

    def test_editor_can_restore_structure_and_feed_back(self):
        text = "Café bulletin Wednesday, April 13, 2011 New desk: all lanes open -- Call again."
        q = segment(self.extended, "bulletin", text, None)
        anchors = {x["kind"]: x for x in q["review"] if "kind" in x}
        self.assertEqual(set(anchors), {"weekday","date","colon","dash"})
        e = anchors["weekday"]
        self.assertEqual(e["mark_start"], e["mark_end"])
        self.assertEqual(text[e["end"]:], " Wednesday, April 13, 2011 New desk: all lanes open -- Call again.")
        for item in anchors.values():
            item["decision"] = 1 - item["prediction"]
        feedback = validated_edits(q, text)
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"feedback"; p.write_text(dump(feedback))
            edits = load_edits([p])
        retrained = fit(self.train, edits)
        self.assertNotEqual(retrained["structure_weights"], self.extended["structure_weights"])
        with self.assertRaisesRegex(ValueError, "outside"):
            fit(self.train, edits, profile="punctuation")
        with self.assertRaisesRegex(ValueError, "outside"):
            segment(self.base,"bulletin",text,None,edits)
        fixed = segment(retrained, "bulletin", text, None, edits)
        ends = {x["end"] for x in fixed["segments"]}
        self.assertEqual("".join(x["text"] for x in fixed["segments"]), text)
        for item in anchors.values():
            self.assertEqual(item["end"] in ends, bool(item["decision"]))

    def test_overlapping_anchors_resolve_to_one_decision(self):
        text = "Done. Monday, May 2, 2022 Tuesday, May 3, 2022 Break"
        anchors = list(active_candidates(text,"structure"))
        ends = [c["end"] for c in anchors]
        self.assertEqual(ends, sorted(set(ends)))
        self.assertNotIn("kind", anchors[0])
        self.assertEqual([c["kind"] for c in anchors[1:]], ["date","date"])
