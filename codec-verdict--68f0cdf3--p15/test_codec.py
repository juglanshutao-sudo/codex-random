import codecs
import json
import subprocess
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from model import BASE, CORPUS, DEFAULT_MODEL, load, rows, save, train
from verdict import LIMIT, analyze


class ResearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = load()

    def test_partition(self):
        records = rows()
        for field in ("source", "text", "original"):
            parts = [{r[field] for r in records if r["split"] == split} for split in ("train", "dev", "test")]
            self.assertTrue(all(parts))
            self.assertFalse(parts[0] & parts[1] or parts[0] & parts[2] or parts[1] & parts[2])

    def test_training_is_reproducible_and_ignores_evaluation(self):
        examples = rows()
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "model.gz"
            save(train(examples + [dict(split="test", text="ignored")]), dest)
            self.assertEqual(sha256(dest.read_bytes()).digest(), sha256(DEFAULT_MODEL.read_bytes()).digest())

    def test_conditional_distributions(self):
        for p in self.profiles:
            for ctx in (b"", b"x", b"wi", bytes([255, 0])):
                probs = [2 ** -list(p.bits(ctx + bytes([i])))[-1] for i in range(256)]
                self.assertAlmostEqual(sum(probs), 1)

    def test_ascii_aliases(self):
        v = analyze(b"flight no. 310", self.profiles)
        self.assertEqual(v["status"], "equivalent")
        self.assertEqual(len(v["groups"]), 1)
        self.assertEqual(len(v["groups"][0]["encodings"]), 8)

    def test_non_ascii_aliases(self):
        s = "La fenêtre a été créée avec succès.".encode("cp1252")
        v = analyze(s, self.profiles)
        self.assertEqual(v["status"], "equivalent")
        self.assertEqual(set(v["groups"][0]["encodings"]), {"cp1252", "iso8859-1"})

    def test_competing_and_local_evidence(self):
        data = (BASE / "examples/archive-note.bin").read_bytes()
        v = analyze(data, self.profiles)
        self.assertEqual(v["status"], "decided")
        self.assertEqual(v["groups"][0]["encodings"], ["cp1251"])
        self.assertGreater(v["margin"], 0)
        self.assertGreater(len(v["groups"]), 1)
        for w in v["evidence"]:
            self.assertEqual(bytes.fromhex(w["hex"]), data[w["start"]:w["end"]])
        self.assertTrue(any(x.get("start") == 0 for x in v["excluded"]))

    def test_hard_and_short_cases(self):
        for data in (b"", b"a\x00b", b"xx\x1b[0m", b"caf\xe9", codecs.BOM_UTF8 + b"\xff",
                     codecs.BOM_UTF16_LE + b"\x80"):
            self.assertEqual(analyze(data, self.profiles)["status"], "review")
        with self.assertRaises(ValueError):
            analyze(b"a" * (LIMIT + 1), self.profiles)

    def test_bom_precedence(self):
        for enc in ("utf-8-sig", "utf-16", "utf-32"):
            v = analyze("冬至".encode(enc), self.profiles)
            self.assertEqual(v["status"], "signature")
            self.assertEqual(v["groups"][0]["preview"], "冬至")

    def test_export_preserves_source(self):
        original = BASE / "examples/archive-note.bin"
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "note.txt"
            args = [sys.executable, str(BASE / "cli.py"), "export", str(original),
                    "--encoding", "cp1251", "--output", str(dest)]
            subprocess.run(args, check=True, capture_output=True)
            self.assertEqual(dest.read_bytes(), original.read_bytes().decode("cp1251").encode())
            self.assertNotEqual(subprocess.run(args, capture_output=True).returncode, 0)
            self.assertNotEqual(subprocess.run(args[:-1] + [str(original)], capture_output=True).returncode, 0)

    def test_json_cli(self):
        raw = subprocess.check_output([sys.executable, str(BASE / "cli.py"), "inspect",
                                      str(BASE / "examples/archive-note.bin"), "--json"])
        self.assertEqual(json.loads(raw)["groups"][0]["encodings"], ["cp1251"])


if __name__ == "__main__":
    unittest.main()
