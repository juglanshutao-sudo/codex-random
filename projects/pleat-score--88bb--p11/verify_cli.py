import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, main

from score import pitch

ROOT = Path(__file__).resolve().parent


def run(*args):
    return subprocess.run([sys.executable,str(ROOT/"pleat.py"),*map(str,args)],capture_output=True,text=True)


class CLI(TestCase):
    def test_replay_waltz(self):
        p = run(ROOT/"examples/quay-waltz.json","--format","json")
        self.assertEqual(p.returncode,0,p.stderr)
        result = json.loads(p.stdout)
        layout = json.loads((ROOT/"examples/dg.json").read_text())
        rows = {row["name"]:row["buttons"] for row in layout["rows"]}
        air = result["start_air"]
        direction = pos = None
        turns = travel = at = 0
        for event in result["events"]:
            self.assertEqual(event["tick"],at)
            at += event["ticks"]
            d = event["direction"]
            if d:
                row = event["row"]
                button = event["button"]
                self.assertEqual(pitch(rows[row][button-1][d=="pull"]),event["pitch"])
                air += event["ticks"]*(1 if d=="pull" else -1)
                next_pos = (list(rows).index(row),button)
                if pos:
                    leap = sum(abs(a-b) for a,b in zip(pos,next_pos))
                    self.assertLessEqual(leap,4)
                    travel += leap
                    turns += d!=direction
                direction,pos = d,next_pos
            self.assertEqual(air,event["air"])
            self.assertTrue(0<=air<=result["capacity"])
        self.assertEqual((at,turns,travel),(48,4,31))
        self.assertEqual((result["turns"],result["travel"]),(turns,travel))

    def test_diagnostic_is_first_impossible_event(self):
        p = run(ROOT/"examples/air-limit.json","--format","json")
        self.assertEqual(p.returncode,1,p.stderr)
        info = json.loads(p.stdout)
        self.assertEqual((info["event"],info["tick"],info["note"]),(3,6,"D4"))
        self.assertIn("air", info["rejections"])

    def test_invalid_and_input_protection(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"draft.json"
            path.write_text('{"title":"one","title":"two"}')
            p = run(path)
            self.assertEqual(p.returncode,2)
            self.assertIn("duplicate JSON key",p.stderr)
            p = run(path,"-o",path)
            self.assertEqual(p.returncode,2)
            self.assertIn("replace an input",p.stderr)
            self.assertIn('"title":"one"',path.read_text())

    def test_export_replaces_file_after_successful_read(self):
        with TemporaryDirectory() as tmp:
            output = Path(tmp)/"tab.txt"
            p = run(ROOT/"examples/quay-waltz.json","-o",output)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertIn("4. Return to the quay",output.read_text())
            invalid = run(Path(tmp)/"missing.json","-o",output)
            self.assertEqual(invalid.returncode,2)
            self.assertIn("4. Return to the quay",output.read_text())

    def test_pitch_spelling(self):
        self.assertEqual(pitch("A#4"),pitch("Bb4"))
        self.assertEqual(pitch("Cb4"),pitch("B3"))


if __name__ == "__main__":
    main()
