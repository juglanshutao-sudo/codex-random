"""End-to-end fixtures and frame enumeration for the transfer and recut file formats."""
import csv
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from pull import Edit, calculate
from timecode import RATES, format_tc, parse

ROOT = Path(__file__).resolve().parent


def rows(folder, name):
    with (folder / name).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def command(edl, reels, out, *extra, rate="25"):
    return subprocess.run([sys.executable, "-B", str(ROOT / "pull.py"), str(edl), str(reels),
                           "--out", str(out), "--rate", rate, *extra], capture_output=True, text=True)


class Reels(unittest.TestCase):
    def test_reopen_valid_demo(self):
        with TemporaryDirectory() as temp:
            out = Path(temp) / "report"
            proc = command(ROOT/"samples/cut.edl", ROOT/"samples/reels.csv", out, "--before", "5", "--after", "4")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            pulls = rows(out, "pulls.csv")
            self.assertEqual([(r["reel"], int(r["in_frame"]), int(r["out_frame"])) for r in pulls],
                             [("CAM_A", 8, 29), ("CAM_A", 35, 45), ("CAM_B", 5, 24)])
            maps = rows(out, "recut.csv")
            self.assertEqual(len(maps), 5)
            for row in maps:
                pull = next(p for p in pulls if p["pull_id"] == row["pull_id"])
                for side in ("in", "out"):
                    self.assertEqual(int(row[f"offset_{side}"]) + int(pull["in_frame"]),
                                     parse(row[f"src_{side}_tc"], "25"))
            self.assertEqual([d["event"] for d in rows(out, "diagnostics.csv")], ["001", "004", "005"])
            stats = json.loads((out/"summary.json").read_text())
            self.assertEqual((stats["requested_available_frames"], stats["pull_frames"], stats["saved_frames"]),
                             (78, 50, 28))
            self.assertEqual(command(ROOT/"samples/cut.edl", ROOT/"samples/reels.csv", out).returncode, 2)
            self.assertEqual(stats, json.loads((out/"summary.json").read_text()))

    def test_reopen_incomplete_demo(self):
        with TemporaryDirectory() as temp:
            out = Path(temp) / "report"
            proc = command(ROOT/"samples/problems.edl", ROOT/"samples/reels.csv", out, "--before", "5", "--after", "4")
            self.assertEqual(proc.returncode, 1, proc.stderr)
            issues = rows(out, "diagnostics.csv")
            self.assertEqual({r["code"] for r in issues}, {"MOTION", "UNSUPPORTED_ROW", "CONTENT_SHORT", "UNKNOWN_REEL", "HANDLE_SHORT"})
            self.assertIn(("8", "005", "MOTION"), [(r["line"], r["event"], r["code"]) for r in issues])
            maps = rows(out, "recut.csv")
            self.assertEqual([r["status"] for r in maps], ["partial", "partial", "unknown_reel"])
            self.assertEqual((maps[0]["content_head_missing"], maps[0]["covered_rec_in_tc"]), ("3", "01:00:00:03"))
            self.assertEqual((maps[1]["content_tail_missing"], maps[1]["covered_rec_out_tc"]), ("5", "01:00:00:18"))
            self.assertEqual(maps[2]["pull_id"], "")
            self.assertEqual(json.loads((out/"summary.json").read_text())["status"], "incomplete")

    def test_effect_annotations(self):
        # Event IDs may repeat, so the physical event line owns every modifier.
        first = "007 CAM_A V C 00:00:00:10 00:00:00:15 01:00:00:00 01:00:00:05"
        effect = "007 CAM_B V C 00:00:00:10 00:00:00:15 01:00:00:05 01:00:00:10"
        last = "008 CAM_B V C 00:00:00:20 00:00:01:00 01:00:00:10 01:00:00:15"
        freeze = "* * FREEZE FRAME"
        motion = "M2 CAM_B 0.00 00:00:00:10"
        cases = [
            ([freeze], ["FREEZE_FRAME"]),
            (["* FROM CLIP NAME: closeup.mov", freeze], ["FREEZE_FRAME"]),
            ([freeze, motion], ["FREEZE_FRAME", "MOTION"]),
            ([motion, freeze], ["MOTION", "FREEZE_FRAME"]),
        ]
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            for index, (annotations, codes) in enumerate(cases):
                with self.subTest(annotations=annotations):
                    edl = folder / "cut.edl"
                    edl.write_text("\n".join([first, effect, *annotations, last,
                                              "* FROM CLIP NAME: FREEZE FRAME.mov"]))
                    out = folder / str(index)
                    result = command(edl, ROOT/"samples/reels.csv", out)
                    self.assertEqual(result.returncode, 1, result.stdout)
                    issues = rows(out, "diagnostics.csv")
                    self.assertEqual([r["code"] for r in issues], codes)
                    self.assertEqual([int(r["line"]) for r in issues],
                                     [i for i, text in enumerate(annotations, 3) if text in (freeze, motion)])
                    self.assertTrue(all((r["event"], r["reel"]) == ("007", "CAM_B") for r in issues))
                    maps = rows(out, "recut.csv")
                    self.assertEqual([r["line"] for r in maps], ["1", str(3+len(annotations))])
                    self.assertEqual([r["status"] for r in maps], ["full", "full"])
                    self.assertEqual(json.loads((out/"summary.json").read_text())["status"], "incomplete")
                    self.assertEqual(sum(int(p["frames"]) for p in rows(out, "pulls.csv")), 10)

    def test_fatal_and_empty_inputs(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            out = folder / "report"
            edl, inv = folder/"cut", folder/"reels"
            inv.write_text("reel,start,end\nA,00:00:00:00,00:00:01:00\n")
            edl.write_text("FCM: DROP FRAME\n")
            self.assertEqual(command(edl, inv, out).returncode, 2)
            self.assertFalse(out.exists())
            edl.write_text("")
            self.assertEqual(command(edl, inv, out, "--before", "-1").returncode, 2)
            self.assertEqual(command(edl, inv, out).returncode, 1)
            self.assertEqual(rows(out, "diagnostics.csv")[0]["code"], "EMPTY_EDL")
            inv.write_text("reel,start,end\nA,23:59:59:20,00:00:00:00\n")
            self.assertEqual(command(edl, inv, folder/"bad").returncode, 2)
            self.assertFalse((folder/"bad").exists())

    def test_record_conflicts(self):
        from pull import record_conflicts
        rng = Random(20261203)
        for _ in range(400):
            edits = []
            for line in range(1, rng.randrange(2, 25)):
                a, b = sorted(rng.sample(range(40), 2))
                edits.append(Edit(line, "001", "R", 0, b-a, a, b))
            expected = {a.line for a in edits for b in edits if a.line != b.line and
                        max(a.record, b.record) < min(a.record_end, b.record_end)}
            conflicts = record_conflicts(edits)
            self.assertEqual(set(conflicts), expected)
            for edit in edits:
                if edit.line in conflicts:
                    other = conflicts[edit.line]
                    self.assertNotEqual(edit.line, other.line)
                    self.assertGreater(min(edit.record_end, other.record_end),
                                       max(edit.record, other.record))

    def test_receiver_integrity(self):
        import shutil
        with TemporaryDirectory() as temp:
            root = Path(temp)
            def receive(path):
                return subprocess.run([sys.executable, "-B", str(ROOT/"handoff.py"), str(path)],
                                      capture_output=True, text=True)
            out = root/"sent"
            self.assertEqual(command(ROOT/"samples/track-conflict.edl", ROOT/"samples/reels.csv", out).returncode, 1)
            maps = rows(out, "recut.csv")
            self.assertEqual([r["track_status"] for r in maps], ["conflict", "conflict", "clear"])
            self.assertEqual([r["status"] for r in maps], ["full", "full", "full"])
            issues = rows(out, "diagnostics.csv")
            self.assertEqual([(r["event"], r["line"]) for r in issues], [("001", "3"), ("002", "4")])
            self.assertTrue(all("01:00:00:08" in r["detail"] and "2 frames" in r["detail"] for r in issues))
            copy = root/"received"
            shutil.copytree(out, copy)
            self.assertEqual(receive(copy).returncode, 1)
            valid = root/"good"
            self.assertEqual(command(ROOT/"samples/cut.edl", ROOT/"samples/reels.csv", valid).returncode, 0)
            self.assertEqual(receive(valid).returncode, 0)
            shutil.copy(valid/"recut.csv", copy/"recut.csv")
            changed = receive(copy)
            self.assertEqual(changed.returncode, 2)
            self.assertIn("recut.csv", changed.stderr)
            (valid/"pulls.csv").unlink()
            self.assertEqual(receive(valid).returncode, 2)

    def test_drop_frame_cli(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            inv, edl = folder/"reels", folder/"cut"
            inv.write_text("reel,start,end\nD,00:00:59;25,00:10:00;04\n")
            edl.write_text("FCM: DROP FRAME\n001 D V C 00:00:59;29 00:01:00;03 00:00:00;00 00:00:00;02\n"
                           "002 D V C 00:09:59;29 00:10:00;01 00:00:00;02 00:00:00;04\n"
                           "003 D V C 00:01:00;01 00:01:00;03 00:00:00;04 00:00:00;06\n")
            out = folder / "df"
            self.assertEqual(command(edl, inv, out, rate="29.97df").returncode, 1)
            self.assertEqual([r["frames"] for r in rows(out, "pulls.csv")], ["2", "2"])
            self.assertEqual(rows(out, "diagnostics.csv")[0]["event"], "003")

    def test_all_minute_boundaries(self):
        for rate, base in RATES.items():
            drop = rate == "29.97df"
            sep = ";" if drop else ":"
            expected = 0
            for minute in range(1440):
                h, m = divmod(minute, 60)
                first = 2 if drop and m % 10 else 0
                first_tc = f"{h:02}:{m:02}:00{sep}{first:02}"
                last_tc = f"{h:02}:{m:02}:59{sep}{base-1:02}"
                for label, frame in [(first_tc, expected), (last_tc, expected + 60*base-first-1)]:
                    self.assertEqual(parse(label, rate), frame)
                    self.assertEqual(format_tc(frame, rate), label)
                expected += 60*base-first
            with self.assertRaises(ValueError):
                parse(f"00:00:00{sep}{base}", rate)

    def test_enumerated_requests(self):
        rng = Random(2907)
        for _ in range(500):
            reels = {"A": (8, 24), "B": (5, 18)}
            edits = []
            pre, post = rng.randrange(9), rng.randrange(9)
            expected = {r:set() for r in reels}
            for line in range(1, rng.randrange(2, 18)):
                reel = rng.choice(tuple(reels))
                start, end = sorted(rng.sample(range(32), 2))
                edits.append(Edit(line, str(line), reel, start, end, line*100, line*100+end-start))
                expected[reel].update(set(range(start-pre, end+post)).intersection(range(*reels[reel])))
            pulls, maps, stats = calculate(edits, reels, pre, post, "24", [])
            actual = {r:[] for r in reels}
            origins = {}
            for p in pulls:
                actual[p["reel"]].extend(range(p["in_frame"], p["out_frame"]))
                origins[p["pull_id"]] = p["in_frame"]
            self.assertEqual(actual, {r:sorted(s) for r,s in expected.items()})
            self.assertEqual(stats["pull_frames"], sum(map(len, expected.values())))
            for edit, row in zip(edits, maps):
                wanted = set(range(edit.start, edit.end))
                known = set(range(*reels[edit.reel]))
                self.assertEqual(row["content_head_missing"]+row["content_tail_missing"], len(wanted-known))
                self.assertEqual(row["pre_missing"], len(set(range(edit.start-pre, edit.start))-known))
                self.assertEqual(row["post_missing"], len(set(range(edit.end, edit.end+post))-known))
                if wanted & known:
                    origin = origins[row["pull_id"]]
                    self.assertEqual(set(range(origin+row["offset_in"], origin+row["offset_out"])), wanted & known)
                else:
                    self.assertNotIn("offset_in", row)


if __name__ == "__main__":
    unittest.main(verbosity=2)
