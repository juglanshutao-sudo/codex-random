import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from clerk import load_edits, load_model, segment, validated_edits
from core import candidates, evaluate, fit, read_documents

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "examples/model.json"
SAMPLE = ROOT / "examples/dispatch.txt"
TRAIN = ROOT / "data/train.jsonl"
HOLDOUT = ROOT / "data/holdout.jsonl"


class ClerkTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.temp = Path(self.folder.name)

    def run_cli(self, *args, success=True):
        result = subprocess.run([sys.executable, str(ROOT / "clerk.py"), *map(str, args)],
                                capture_output=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(result.returncode, 0 if success else 2, result.stderr.decode())
        return result

    def test_repeat_training_and_scores(self):
        output = self.temp / "model"
        self.run_cli("train", TRAIN, output, "--candidates", "punctuation")
        self.assertEqual(output.read_bytes(), MODEL.read_bytes())
        result = self.run_cli("score", output, HOLDOUT)
        self.assertEqual(result.stdout, (ROOT / "evidence/v0.json").read_bytes())
        self.assertEqual(len(json.loads(result.stdout)["documents"]), 6)

    def test_round_trip_and_relearn(self):
        feedback, model = self.temp / "feedback", self.temp / "model"
        self.run_cli("correct", SAMPLE, ROOT / "examples/checked.json", feedback)
        self.assertEqual(feedback.read_bytes(), (ROOT / "examples/feedback.json").read_bytes())
        self.run_cli("train", TRAIN, model, "--candidates", "punctuation", "--feedback", feedback)
        after = self.run_cli("segment", model, SAMPLE, "--id", "rehearsal-notes")
        self.assertEqual(after.stdout, (ROOT / "examples/after.json").read_bytes())
        accepted = self.run_cli("segment", model, SAMPLE, "--id", "rehearsal-notes", "--apply", feedback)
        self.assertEqual(accepted.stdout, (ROOT / "examples/accepted.json").read_bytes())
        ends = {seg["end"] for seg in json.loads(accepted.stdout)["segments"]}
        self.assertFalse({41,72,129,150} & ends)
        self.assertEqual(json.loads(accepted.stdout)["confirmed_count"], 4)

    def test_source_offsets(self):
        text = '🕰 A.\r\n“B!?”  C。\tTail e\u0301  '
        path = self.temp / "source.txt"
        path.write_bytes(text.encode())
        result = json.loads(self.run_cli("segment", MODEL, path).stdout)
        self.assertEqual("".join(r["text"] for r in result["segments"]), text)
        self.assertEqual(result["source_length"], len(text))
        start = 0
        for row in result["segments"]:
            self.assertEqual(row["start"], start)
            self.assertEqual(text[start:row["end"]], row["text"])
            start = row["end"]
        self.assertEqual(start, len(text))
        self.assertTrue(any(text[r["mark_start"]:r["end"]] == '!?”' for r in result["review"]))

    def test_empty_whitespace_and_unterminated(self):
        model = load_model(MODEL)
        for text in ["", " \r\n", "a final unpunctuated sentence", "A！  "]:
            report = segment(model, "x", text, 0)
            self.assertEqual(report["review"], [])
            self.assertEqual("".join(s["text"] for s in report["segments"]), text)

    def test_duplicate_id_and_renamed_content_leaks(self):
        doc = read_documents(TRAIN)[0]
        model = load_model(MODEL)
        for bad in [{**doc,"text":"different."},
                    {**doc,"id":"renamed", "text":doc["text"].replace(" ", "\n ")}]:
            with self.assertRaisesRegex(ValueError, "used in training"):
                evaluate(model, [bad])

    def test_uncertainty_queue(self):
        full = json.loads(self.run_cli("segment", MODEL, SAMPLE).stdout)
        short = json.loads(self.run_cli("segment", MODEL, SAMPLE, "--limit", 2).stdout)
        self.assertEqual(full["review"][:2], short["review"])
        self.assertEqual(full["segments"], short["segments"])
        margins = [abs(r["p_boundary"]-.5) for r in full["review"]]
        self.assertEqual(margins, sorted(margins))

    def test_source_changed_invalidates_review(self):
        path = self.temp / "changed"
        path.write_bytes(SAMPLE.read_bytes() + b" ")
        target = self.temp / "old-output"
        target.write_text("keep")
        r = self.run_cli("correct", path, ROOT/"examples/checked.json", target, success=False)
        self.assertIn(b"hash mismatch",r.stderr)
        self.assertEqual(target.read_text(), "keep")

    def test_decisions_require_explicit_confirmation(self):
        source = SAMPLE.read_bytes().decode()
        review = json.loads((ROOT/"examples/review.json").read_text())
        with self.assertRaisesRegex(ValueError, "no confirmed"):
            validated_edits(review, source)
        for key,value in [("decision", True),("end", 1),("mark_start",999)]:
            clean = json.loads((ROOT/"examples/checked.json").read_text())
            clean["review"][0][key]=value
            with self.assertRaises(ValueError):
                validated_edits(clean, source)

    def test_conflicting_feedback_and_identity(self):
        feedback=ROOT/"examples/feedback.json"
        changed=json.loads(feedback.read_text()); changed["labels"][0]["decision"]=1
        path=self.temp/"opposite"
        path.write_text(json.dumps(changed))
        with self.assertRaisesRegex(ValueError, "conflicting"):
            load_edits([feedback, path])
        with self.assertRaisesRegex(ValueError, "identity"):
            fit([{"id":"rehearsal-notes","text":"Different.","ends":[10]}], load_edits([feedback]))
        self.run_cli("segment", MODEL, SAMPLE, "--id", "wrong", "--apply", feedback, success=False)

    def test_score_counts_non_candidates(self):
        doc = {"id": "x", "text": "Heading\nHello! Bye", "ends": [7,14,18]}
        self.assertEqual([c["end"] for c in candidates(doc["text"])],[14])
        result=evaluate(load_model(MODEL),[doc])
        self.assertEqual(result["overall"]["split_all"]["fn"],1)
        self.assertTrue(any(x["end"]==7 and not x["candidate"] for x in result["errors"]))

    def test_invalid_inputs_and_overwrite_guard(self):
        path=self.temp/"data"
        path.write_text('{"id":"x","text":"x.","ends":[true]}\n')
        self.run_cli("train",path,self.temp/"model",success=False)
        before=path.read_bytes()
        self.run_cli("segment",MODEL,path,"-o",path,success=False)
        self.assertEqual(path.read_bytes(),before)
        self.run_cli("segment",path,SAMPLE,success=False)
        self.run_cli("segment",MODEL,SAMPLE,"--limit",-1,success=False)


if __name__ == "__main__":
    unittest.main()
