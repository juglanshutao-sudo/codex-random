from dataclasses import asdict
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from lexicon import BOUNDARY, FORMAT, Model, Rule, atomic_write, train
from merge_lexicon import audit

ROOT = Path(__file__).resolve().parent


class TrainingTests(unittest.TestCase):
    def test_course_worked_example(self):
        words = [(b"hug", 10), (b"pug", 5), (b"pun", 12), (b"bun", 4), (b"hugs", 5)]
        data = b" ".join(w for w, n in words for _ in range(n))
        model = train([data], 3)
        self.assertEqual(model.rules, (Rule(117, 103, 20, 20), Rule(117, 110, 16, 16),
                                     Rule(104, 256, 15, 15)))
        self.assertEqual([s.token for s in model.encode(b"thug")], [116, 258])

    def test_overlap_weight_and_ties(self):
        m = train([b"aaaaa aaaaa aaaaa aa aa b"], 1)
        self.assertEqual(m.rules, (Rule(97, 97, 14, 8),))
        self.assertEqual([s.token for s in m.encode(b"aaaaa")], [256, 256, 97])
        for doc in [b"cd ab", b"ab cd"]:
            self.assertEqual(train([doc], 1, 1).rules[0], Rule(97, 98, 1, 1))

    def test_document_and_white_boundaries(self):
        data = b"a b\tc\rd\ne\vf\fg"
        m = train([data, b"a", b"b"], 20, 1)
        self.assertEqual(len(m.rules), 0)
        self.assertEqual(train([b"abba"], 0).rules, ())
        self.assertEqual(train([b"", b"\n"], 100).rules, ())
        self.assertEqual(train([b"aa"], 10, 2).rules, ())

    def test_bytes_and_lineage(self):
        m = train([(ROOT/"examples/train.txt").read_bytes()], 64)
        rng = random.Random(83)
        for data in [b"", bytes(range(256)), "café🦭港 ".encode(), b"\x00\xff"] + [
                rng.randbytes(rng.randrange(100)) for _ in range(64)]:
            ex = m.explain(data)
            self.assertEqual(m.decode([s["token"] for s in ex]), data)
            pos = 0
            for s in ex:
                self.assertEqual(s["start"], pos)
                self.assertEqual(bytes.fromhex(s["hex"]), data[pos:s["end"]])
                for node in s["lineage"]:
                    self.assertEqual(data[node["start"]:node["split"]], m.payload[node["left"]])
                    self.assertEqual(data[node["split"]:node["end"]], m.payload[node["right"]])
                    self.assertEqual(256 + node["rank"], node["token"])
                self.assertEqual(len(s["lineage"]), s["end"] - pos - 1)
                pos = s["end"]
            self.assertEqual(pos, len(data))


class StorageTests(unittest.TestCase):
    def test_malformed_models(self):
        valid = asdict(Rule(97, 97, 2, 1))
        bad = [dict(valid, left=True), dict(valid, right=256), dict(valid, left=32),
               dict(valid, adjacent=3), dict(valid, replacements=0), dict(valid, left=98),
               dict(valid, undocumented=0)]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"model"
            for rule in bad:
                p.write_text(json.dumps({"format": FORMAT, "boundary": BOUNDARY, "rules": [rule]}))
                with self.assertRaises(ValueError):
                    Model.load(p)
            for raw in [b"{}", b"{", b'{"rules":[],"rules":[]}', b"["*2500]:
                p.write_bytes(raw)
                with self.assertRaises(ValueError):
                    Model.load(p)
        with self.assertRaises(ValueError):
            Model([Rule(97, 97, 1, 1)]*2)
        with self.assertRaises(ValueError):
            Model([Rule(97, 97, 1, 1)]+[Rule(i, i, 1, 1) for i in range(256, 266)])

    def test_failed_save_preserves_original(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"out"
            p.write_bytes(b"original")
            with patch("lexicon.os.replace", side_effect=OSError("injected write failure")):
                with self.assertRaises(OSError):
                    atomic_write(p, b"new")
            self.assertEqual(p.read_bytes(), b"original")
            self.assertEqual(list(Path(d).iterdir()), [p])

    def test_cli_roundtrip_and_invalid_input(self):
        def cli(*args):
            return subprocess.run([sys.executable, str(ROOT/"merge_lexicon.py"), *args],
                                  capture_output=True, check=False)
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            m, raw, ids, out = (d/n for n in ("model", "input", "ids", "decoded"))
            raw.write_bytes(bytes(range(256)) + b"\xffaaaaaaa")
            self.assertEqual(cli("train", m, ROOT/"examples/train.txt").returncode, 0)
            saved = m.read_bytes()
            self.assertEqual(cli("train", m, m).returncode, 2)
            self.assertEqual(m.read_bytes(), saved)
            encoded = cli("encode", m, raw)
            self.assertEqual(encoded.returncode, 0)
            ids.write_bytes(encoded.stdout)
            self.assertEqual(cli("decode", m, ids, out).returncode, 0)
            self.assertEqual(raw.read_bytes(), out.read_bytes())
            for invalid in [b"[-1]", b"[true]", b"[9999999]", b'{"ids":[]}', b"["]:
                ids.write_bytes(invalid)
                self.assertEqual(cli("decode", m, ids, out).returncode, 2)
                self.assertEqual(raw.read_bytes(), out.read_bytes())

    def test_audit_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/"docs"
            row = '{"id":"x","language":"en","text":""}\n'
            f.write_text(row)
            m = Model([])
            self.assertEqual(audit(m, f)["learned_tokens"], 0)
            for invalid in ["", row*2, "{"]:
                f.write_text(invalid)
                with self.assertRaises(ValueError):
                    audit(m, f)


if __name__ == "__main__":
    unittest.main()
