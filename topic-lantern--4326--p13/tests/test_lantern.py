import copy
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from threadpoolctl import threadpool_limits

from lantern import Model, TOKEN, records, render, train

ROOT = Path(__file__).resolve().parents[1]
EDITION = ROOT / "evidence" / "edition"


class LanternTests(unittest.TestCase):
    def test_frozen_edition(self):
        data = records(ROOT / "fixtures/federalist.jsonl", True)
        unseen = records(ROOT / "fixtures/unseen.jsonl", False)
        groups = {r["group"] for r in data}
        self.assertTrue(groups.isdisjoint(r["group"] for r in unseen))
        train_text = [r["text"] for r in data if r["split"] == "train"]
        vec = TfidfVectorizer(token_pattern=TOKEN, stop_words="english", min_df=2,
                              sublinear_tf=True, max_features=1600).fit(train_text)
        model = Model.load(EDITION / "model.json.gz")
        self.assertEqual(model.words, vec.get_feature_names_out().tolist())
        np.testing.assert_allclose(model.idf, vec.idf_)
        for rec in unseen[:3]:
            x, _, _ = model.vector(rec["text"])
            np.testing.assert_allclose(x, vec.transform([rec["text"]]).toarray()[0])
        projections = [json.loads(s) for s in (ROOT/"evidence/new-projections.jsonl").read_text().splitlines()]
        for rec, projected in zip(unseen, projections, strict=True):
            got = model.project(rec)
            np.testing.assert_allclose(got["shares"], projected["shares"])
            self.assertAlmostEqual(got["residual"], projected["residual"])
            self.assertAlmostEqual(sum(got["shares"]), 1)
        cards = json.loads((EDITION/"cards.json").read_text())
        original = {r["id"]:r for r in data if r["split"] == "train"}
        for card in cards["topics"]:
            for p in card["representatives"]:
                self.assertEqual(p["text"], original[p["id"]]["text"])
                self.assertEqual(p["line"], original[p["id"]]["line"])

    def test_empty_unknown_and_stopwords(self):
        m = Model.load(EDITION/"model.json.gz")
        for s in ("", "the and in", "未登录词", "quasixyzzy plugh"):
            p = m.project({"id":"x", "text":s})
            self.assertIsNone(p["topic"])
            self.assertIsNone(p["residual"])
            self.assertEqual(p["status"], "no_vocabulary")
            self.assertFalse(any(p["shares"]))

    def test_independent_mini_corpus_and_edit(self):
        rows = [
            dict(id="a1",group="a",split="train",text="violet crocus garden"),
            dict(id="a2",group="a",split="train",text="violet crocus petals"),
            dict(id="b1",group="b",split="train",text="copper motor bearing"),
            dict(id="b2",group="b",split="train",text="copper motor wire"),
            dict(id="c1",group="c",split="holdout",text="copper outoftraining"),
            dict(id="d1",group="d",split="holdout",text="unfamiliar only")]
        with TemporaryDirectory() as tmp, threadpool_limits(limits=1):
            path = Path(tmp)/"input"
            dest = Path(tmp)/"run"
            path.write_text("\n".join(map(json.dumps,rows)))
            metrics = train(path, dest, 2, 7)
            self.assertEqual(metrics["covered_paragraphs"], 1)
            m = Model.load(dest/"model.json.gz")
            self.assertNotIn("outoftraining", m.words)
            self.assertNotEqual(m.project(rows[0])["topic"],m.project(rows[2])["topic"])
            labels = json.loads((dest/"labels.json").read_text())
            cards = json.loads((dest/"cards.json").read_text())
            labels["labels"]["1"] = "编者命名"
            self.assertIn("1. 编者命名",render(cards,labels))
            labels["model_sha256"] = "other"
            with self.assertRaises(ValueError):
                render(cards,labels)
            with self.assertRaisesRegex(ValueError,"already exists"):
                train(path, dest, 2, 7)
            rows[-2]["text"]="entirely alienlexicon"
            path.write_text("\n".join(map(json.dumps,rows)))
            self.assertEqual(train(path,Path(tmp)/"run2",2,7)["status"],"no_covered_holdout")

    def test_invalid_inputs(self):
        a = dict(id="a", group="one", split="train", text="first paragraph")
        b = dict(id="b", group="two", split="holdout", text="second paragraph")
        cases = [("", "empty"), ("not-json", "invalid JSON"), ("{}", "nonempty"),
                 ("\n".join(map(json.dumps,[a,b|{"id":"a"}])), "duplicate id"),
                 ("\n".join(map(json.dumps,[a,b|{"group":"one"}])), "group crosses"),
                 ("\n".join(map(json.dumps,[a,b|{"text":" FIRST   paragraph "}])), "duplicate text"),
                 (json.dumps(a), "both train")]
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"input"
            for text, err in cases:
                path.write_text(text)
                with self.subTest(err=err), self.assertRaisesRegex(ValueError,err):
                    records(path,True)
            path.write_text("\n".join(map(json.dumps,[a,b])))
            with self.assertRaises(ValueError):
                train(path,Path(tmp)/"out",6,5)
            self.assertFalse((Path(tmp)/"out").exists())

    def test_corrupt_model(self):
        m = Model.load(EDITION/"model.json.gz")
        p = copy.deepcopy(m.payload)
        p["basis"][0][0] = -1
        with self.assertRaises(ValueError):
            Model(p)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"model.gz"
            path.write_bytes(gzip.compress(json.dumps({"sha256":"wrong","model":p}).encode()))
            with self.assertRaisesRegex(ValueError,"integrity"):
                Model.load(path)


if __name__=="__main__":
    unittest.main()
