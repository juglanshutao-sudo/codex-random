import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from model import BASE, load
from verdict import analyze


class ReviewRisks(unittest.TestCase):
    line = "Записи журнала аудита отсутствуют. "

    @classmethod
    def setUpClass(cls):
        cls.profiles = load()

    def test_repeated_bytes_raise_auditable_warning(self):
        data = bytes([255]) * 80
        v = analyze(data, self.profiles)
        self.assertEqual(v["status"], "review")
        self.assertEqual(v["risks"][0]["kind"], "low_information")
        self.assertEqual(v["risks"][0]["entropy_bits"], 0)
        self.assertEqual(v["risks"][0]["end"], 80)
        self.assertTrue(v["groups"])

    def test_concatenation_both_orders(self):
        for enc, alt in (("cp1251", "koi8-r"), ("koi8-r", "cp1251")):
            left = (self.line * 5).encode(enc)
            data = left + (self.line * 3).encode(alt)
            v = analyze(data, self.profiles)
            self.assertEqual(v["status"], "review")
            witnesses = [w for w in v["risks"] if w["kind"] == "segment_conflict"
                         and alt in w["encodings"] and w["start"] >= len(left)]
            self.assertTrue(witnesses)
            for w in witnesses:
                s = data[w["start"]:w["end"]]
                self.assertEqual(s.decode(alt), w["preview"])
                self.assertGreaterEqual(w["gain_bits_per_byte"], 1)
                self.assertNotEqual(s.decode(enc), s.decode(alt))

    def test_local_candidate_excluded_globally(self):
        tail = ("日本語の記録を確認してください。" * 6).encode("utf-8")
        data = (self.line * 9).encode("cp1251") + tail
        v = analyze(data, self.profiles)
        self.assertEqual(v["status"], "review")
        self.assertIn("utf-8", [r["encoding"] for r in v["excluded"]])
        self.assertTrue(any("utf-8" in w.get("encodings", []) for w in v["risks"]))

    def test_multilingual_one_encoding(self):
        data = (self.line * 3 + "La fenêtre a été créée avec succès. " * 3
                + "ファイルの種類を指定してください。" * 5).encode()
        v = analyze(data, self.profiles)
        self.assertIn("utf-8", v["groups"][0]["encodings"])
        self.assertFalse(any(w["kind"] == "segment_conflict" for w in v.get("risks", [])))

    def test_partial_export_and_invalid_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = b"\xff\xff" + "日本".encode()
            path = root / "mixed"
            path.write_bytes(data)
            cmd = [sys.executable, str(BASE / "cli.py"), "export", str(path), "--encoding",
                   "utf-8", "--output", str(root / "out"), "--bytes"]
            proc = subprocess.run(cmd + ["2", "8"], capture_output=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual((root / "out").read_bytes(), data[2:])
            for start, end in (("-1", "2"), ("3", "2"), ("2", "99"), ("2", "2"), ("3", "8")):
                args = list(cmd)
                args[-2] = str(root / "invalid")
                self.assertNotEqual(subprocess.run(args + [start, end], capture_output=True).returncode, 0)
                self.assertFalse((root / "invalid").exists())


if __name__ == "__main__":
    unittest.main()
