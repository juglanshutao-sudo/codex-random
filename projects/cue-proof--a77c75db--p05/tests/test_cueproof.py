import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "cueproof.py"
GOLD = (ROOT / "examples/two-speakers.vtt").read_bytes()
RAW = (ROOT / "examples/edit-export.vtt").read_bytes()


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.source = self.directory / "source.vtt"
        self.plan = self.directory / "review.json"
        self.output = self.directory / "copy.vtt"
        self.source.write_bytes(RAW)

    def cli(self, *args, expected=0):
        run = subprocess.run([sys.executable, CLI, *map(str, args)],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, expected, run.stderr + run.stdout)
        self.assertNotIn("Traceback", run.stderr)
        return run.stdout

    def test_exact_export_and_second_plan(self):
        report = json.loads(self.cli("check", self.source, "--json", expected=1))
        self.assertEqual([(i["line"], i["cue"]) for i in report["issues"]],
                         [(9, "id-A"), (13, "id-B")])
        self.cli("plan", self.source, "-o", self.plan)
        self.cli("apply", self.source, self.plan, "-o", self.output)
        self.assertEqual(self.output.read_bytes(), GOLD)
        self.assertEqual(self.source.read_bytes(), RAW)
        self.assertEqual(json.loads(self.cli("plan", self.output))["edits"], [])
        self.cli("check", self.output)

    def test_block_names_can_identify_cues(self):
        self.source.write_text("WEBVTT\n\nSTYLE\n00:00.000 --> 00:01.000\nfirst\n\nREGION\n00:01,000-->00:02.000\nsecond\n")
        report = json.loads(self.cli("check", self.source, "--json", expected=1))
        self.assertEqual(report["cues"], 2)
        self.assertEqual([e["line"] for e in json.loads(self.cli("plan", self.source))["edits"]], [8])

    def test_note_names_and_ambiguous_comment(self):
        self.source.write_text("WEBVTT\n\nnormal\n00:00.000 --> 00:01.000\na\n\nNOTE\n00:01.000 --> 00:02.000\nb\n\nNOTE words\n00:02.000 --> 00:03.000\nc\n\nNOTE sample\n00:03,000-->00:04.000\n")
        report = json.loads(self.cli("check", self.source, "--json", expected=1))
        self.assertEqual(report["cues"], 3)
        self.assertEqual([i["code"] for i in report["issues"]], ["note-timing"])
        self.assertEqual(json.loads(self.cli("plan", self.source))["edits"], [])

    def test_semantic_errors_are_manual(self):
        path = ROOT / "examples/manual.vtt"
        report = json.loads(self.cli("check", path, "--json", expected=1))
        self.assertEqual({i["code"] for i in report["issues"]},
                         {"out-of-order", "duration", "timing"})
        self.assertEqual(json.loads(self.cli("plan", path))["edits"], [])

    def test_source_digest_and_edited_plan(self):
        self.cli("plan", self.source, "-o", self.plan)
        self.source.write_bytes(RAW.replace(b"memo", b"note"))
        self.cli("apply", self.source, self.plan, "-o", self.output, expected=2)
        self.assertFalse(self.output.exists())
        self.source.write_bytes(RAW)
        plan = json.loads(self.plan.read_text())
        plan["edits"][0]["after"] = "arbitrary"
        self.plan.write_text(json.dumps(plan))
        self.cli("apply", self.source, self.plan, "-o", self.output, expected=2)
        self.assertFalse(self.output.exists())

    def test_never_overwrites_source_or_existing_output(self):
        self.cli("plan", self.source, "-o", self.plan)
        self.output.write_bytes(b"prior work")
        self.cli("apply", self.source, self.plan, "-o", self.output, expected=2)
        self.cli("apply", self.source, self.plan, "-o", self.source, expected=2)
        self.cli("plan", self.source, "-o", self.source, expected=2)
        self.assertEqual(self.output.read_bytes(), b"prior work")
        self.assertEqual(self.source.read_bytes(), RAW)

    def test_select_one_line(self):
        self.cli("plan", self.source, "-o", self.plan)
        self.cli("apply", self.source, self.plan, "-o", self.output, "--line", 9)
        plan = json.loads(self.cli("plan", self.output))
        self.assertEqual([e["line"] for e in plan["edits"]], [13])

    def test_non_cue_blocks_line_endings_and_number_formats(self):
        for nl in [b"\r", b"\r\n", b"\n"]:
            blocks = ["WEBVTT", "X-TIMESTAMP-MAP=LOCAL:00:00:00.000,MPEGTS:0", "",
                      "REGION ", "id:main", "", "STYLE\t", "::cue { color:red }", "",
                      "NOTE sample for next edit", "00:02,000-->00:03.000", "",
                      "講者", "100:00:00.000\t-->\t100:00:01,999 region:main",
                      "<v 陳>範例\u2028第一行", "line 2"]
            raw = nl.join(s.encode() for s in blocks)
            self.source.write_bytes(raw)
            self.cli("plan", self.source, "-o", self.plan)
            self.cli("apply", self.source, self.plan, "-o", self.output)
            self.assertEqual(self.output.read_bytes(), raw.replace(b"01,999", b"01.999"))
            self.plan.unlink()
            self.output.unlink()

    def test_invalid_input(self):
        for raw in [b"\xff\xfe", b"not VTT\n\n"]:
            self.source.write_bytes(raw)
            self.cli("plan", self.source, "-o", self.plan, expected=2)
            self.assertFalse(self.plan.exists())

    def test_missing_separators_are_flagged(self):
        for raw in [b"WEBVTT\n00:00.000 --> 00:01.000\na\n\n",
                    b"WEBVTT\n\n00:00.000 --> 00:01.000\na\n00:01.000 --> 00:02.000\nb"]:
            self.source.write_bytes(raw)
            issues = json.loads(self.cli("check", self.source, "--json", expected=1))["issues"]
            self.assertIn("separator", [i["code"] for i in issues])

if __name__ == "__main__":
    unittest.main()
