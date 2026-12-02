from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

from composition import proof
from hyphen_model import (DEFAULT_MODEL, corpus, decode, evaluate, fold, guess,
                          marked_word, restore)
from tex_patterns import PlainPatterns


ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT/"hyphen_lab.py"), *map(str,args)],
                          cwd=ROOT, text=True, capture_output=True)


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = restore(DEFAULT_MODEL)

    def test_source_and_partition(self):
        data = corpus()
        self.assertEqual(len(data), 1753)
        groups = {f: {w[:5] for w in data if fold(w)==f} for f in ("train","dev","test")}
        self.assertFalse(groups["train"] & groups["test"])
        self.assertFalse(groups["dev"] & (groups["train"] | groups["test"]))
        for w in ("yingyong","shuxue","jisuan"):
            self.assertIn(w, data)
        self.assertEqual(decode(marked_word("academy",data["academy"])), ("academy",data["academy"]))

    def test_deterministic_retraining(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d)/"snapshot.json"
            self.assertEqual(run("train","--output",dest).returncode,0)
            self.assertEqual(dest.read_bytes(),DEFAULT_MODEL.read_bytes())

    def test_custom_reopen_and_leak_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            dest, labels = Path(d)/"custom.json", Path(d)/"labels.txt"
            labels.write_text("proof-read-er\n", encoding="utf8")
            self.assertEqual(run("train","--labels",labels,"--output",dest).returncode,0)
            m = restore(dest)
            self.assertEqual(guess(m,"Proofreader"),{5,9})
            self.assertNotEqual(m["weights"], self.model["weights"])
            self.assertEqual(run("correct","proof-reader","--model",dest,"--output",dest).returncode,0)
            self.assertEqual(guess(restore(dest),"proofreader"),{5})
            w = next(w for w in corpus() if fold(w)=="test")
            self.assertEqual(run("correct",w,"--model",dest,"--output",dest).returncode,0)
            self.assertNotEqual(run("evaluate","--model",dest).returncode,0)

    def test_batch_conflict_and_invalid_input(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d)/"model.json"
            dest.write_text("original")
            r = run("correct","hy-phen","hyp-hen","--output",dest)
            self.assertNotEqual(r.returncode,0)
            self.assertEqual(dest.read_text(),"original")
            r = run("predict","proofreader","bad-word")
            self.assertNotEqual(r.returncode,0)
            self.assertEqual(r.stdout,"")
            self.assertEqual(run("correct","hy-phen","HY-PHEN","--output",dest).returncode,0)

    def test_malformed_weight(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d)/"model.json"
            data = json.loads(DEFAULT_MODEL.read_text())
            data["weights"]["bias"] = 10**400
            dest.write_text(json.dumps(data))
            r = run("predict","atlas","--model",dest)
            self.assertNotEqual(r.returncode,0)
            self.assertIn("模型权重无效",r.stderr)
            self.assertNotIn("Traceback",r.stderr)

    def test_evaluation_reproducible(self):
        expected = json.loads((ROOT/"evidence"/"holdout.json").read_text())
        self.assertEqual(evaluate(self.model),expected)
        for k in ("model","agreement","plain_tex","adjacent_majority"):
            result = expected[k]
            self.assertEqual(result["exact_words"]+len(result["errors"]),result["words"])

    def test_pattern_reference_and_width(self):
        tex = PlainPatterns()
        self.assertEqual(tex.positions("associate"),{2,4})
        self.assertEqual(tex.positions("programming"),{3,7})
        for columns, expected in ((2,("", "Hyphenation")), (3,("Hy-", "phenation")),
                                  (7,("Hyphen-", "ation")), (11,("Hyphenation",""))):
            result = proof(self.model,"Hyphenation",columns,2,3)
            self.assertEqual((result["line"],result["next_line"]),expected)
        self.assertEqual(proof(self.model,"Hyphenation",7,3,6)["line"],"")
        with self.assertRaises(ValueError):
            proof(self.model,"word",0,1,1)


if __name__ == "__main__":
    unittest.main()
