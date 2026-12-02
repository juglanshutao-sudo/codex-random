import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image

import scribe as s

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "sample"
RUN = ROOT / "evidence/holdout"


class CorpusWorkflow(unittest.TestCase):
    def test_all_crops_match_the_declared_source_pixels(self):
        results = json.loads((RUN/"predictions.json").read_bytes())["regions"]
        self.assertEqual(len(results), 74)
        for r in results:
            raw = (SAMPLE/r["image"]).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), r["source_sha256"])
            with Image.open(SAMPLE/r["image"]) as source, Image.open(RUN/r["crop"]) as crop:
                self.assertEqual(source.convert("L").crop(r["box"]).tobytes(), crop.tobytes())

    def test_train_and_test_disjoint_and_confusion_matches(self):
        data = json.loads((RUN/"predictions.json").read_bytes())
        trained = json.loads((ROOT/"evidence/model.json").read_bytes())["training_pages"]
        truth = {(r["page"],r["id"]):r["label"] for r in s.rows(SAMPLE/"regions.csv", s.REGION)}
        counts = {(a,b):0 for a in s.ROLES for b in s.ROLES}
        for r in data["regions"]:
            self.assertNotIn(r["page"],trained)
            counts[truth[r["page"],r["id"]],r["prediction"]] += 1
        self.assertEqual(counts,{("body","body"):54,("body","margin"):1,("margin","body"):0,("margin","margin"):19})

    def test_review_rejects_missing_or_stale_entries(self):
        sheet = s.rows(RUN/"review.csv",s.QUEUE)
        with tempfile.TemporaryDirectory() as tmp:
            f, out = Path(tmp)/"sheet.csv", Path(tmp)/"out.json"
            f.write_bytes(s.csv_bytes(s.QUEUE,sheet[1:]))
            with self.assertRaisesRegex(ValueError,"exactly one"):
                s.merge(RUN/"predictions.json",f,out)
            sheet[0]["id"] += "stale"
            f.write_bytes(s.csv_bytes(s.QUEUE,sheet))
            with self.assertRaisesRegex(ValueError,"changed review metadata"):
                s.merge(RUN/"predictions.json",f,out)
            self.assertFalse(out.exists())

    def test_distinct_identity_for_unlabeled_box(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"next.csv"
            page="estor_rechtsgelehrsamkeit02_1758_0819"
            s.mark(SAMPLE,page,"own-box",(5,8,50,30),"",f)
            self.assertEqual(s.rows(f,s.REGION)[-1]["label"],"")
            with self.assertRaisesRegex(ValueError,"out-of-page"):
                s.mark(SAMPLE,page,"bad",(-1,1,4,3),"body",f)

    def test_binary_otsu_stays_stable_on_large_regions(self):
        image = np.repeat(np.array([[22,22,201,201]],dtype=np.uint8),60000,axis=0)
        expected = np.tile([True, True, False, False],(60000,1))
        np.testing.assert_array_equal(s.ink_mask(image),expected)

    def test_saved_override_identifies_one_actual_model_error(self):
        out = json.loads((RUN/"corrected.json").read_bytes())
        edits = [r for r in out["regions"] if r["decision"]=="human"]
        self.assertEqual([(r["id"],r["prediction"],r["role"]) for r in edits],[("tl_28","margin","body")])


if __name__=="__main__":
    unittest.main()
