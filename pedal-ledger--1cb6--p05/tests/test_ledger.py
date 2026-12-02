import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from xml.etree import ElementTree

from examples.make_demo import make_midi, STUDY
from ledger import analyze
from pedal_ledger import write
from smf import MidiError


ROOT = Path(__file__).resolve().parents[1]


def report(track, *others, ppqn=100):
    def end(t):
        return t + [(t[-1][0] if t else 0, "ff2f00")]
    return analyze(make_midi([end(t) for t in (track, *others)], ppqn))


class LedgerTest(unittest.TestCase):
    def test_demo_fixture_and_independent_hand_calculations(self):
        blob = (ROOT / "examples/study.mid").read_bytes()
        self.assertEqual(blob, make_midi(STUDY))
        r = analyze(blob)
        self.assertEqual(r["eof_tick"], 1680)
        self.assertEqual([n["key_ms"] for n in r["notes"]],
                         [250, 750, 187.5, 375, 500, 750, 625])
        self.assertEqual([n["sounding_ms"] for n in r["notes"]],
                         [375, 750, 1125, 875, 500, 750, None])
        self.assertEqual([n["end"] for n in r["notes"]],
                         ["T2E5","T4E2","T3E2","T3E2","T2E8","T4E4",None])
        self.assertEqual(r["notes"][-1]["observed_ms"], 1000)
        for n in r["notes"]:
            for field in ("onset","release","pedal","end"):
                if n[field]:
                    self.assertIn(n[field], r["events"])
        ev = r["events"]["T2E4"]
        self.assertEqual(blob[ev["byte"]:ev["byte"]+3].hex(), "3c4020")
        self.assertEqual(ev["data"], [64,32,128])

    def test_cc64_boundaries_and_repeated_down_preserves_witness(self):
        r = report([(0,"903c50"),(1,"b04040"),(2,"407f"),(5,"803c00"),(9,"b0403f")])
        n = r["notes"][0]
        self.assertEqual((n["key_ms"],n["tail_ms"],n["pedal"],n["end"]), (25,20,"T1E2","T1E5"))

    def test_unreleased_key_at_eof(self):
        r = report([(0,"903c40"),(20,"b04000")])
        n = r["notes"][0]
        self.assertEqual((n["key_ms"], n["sounding_ms"], n["observed_ms"]), (None,None,100))

    def test_no_phantom_tail_if_pedal_after_release(self):
        n = report([(0,"903c50"), (20,"803c00"), (20,"b04040")])["notes"][0]
        self.assertEqual((n["sounding_ms"],n["pedal"]), (100,None))

    def test_all_eot_not_first_eot_is_boundary(self):
        r = report([(0,"903c50"), (4,"803c00")], [(1,"b04040"),(10,"403f")])
        self.assertEqual(r["notes"][0]["sounding_ms"], 50)

    def test_same_pitch_overlap_uses_fifo_with_warning(self):
        r = report([(0,"903c20"),(4,"3c60"),(7,"803c00"),(10,"3c20"),(12,"3c20")])
        self.assertEqual([n["key_ms"] for n in r["notes"]], [35,30])
        self.assertTrue(all(n["pairing"] == "fifo_overlap" for n in r["notes"]))
        self.assertEqual([w["code"] for w in r["warnings"]], ["overlapping_attacks","orphan_note_off"])

    def test_same_channel_different_ports(self):
        r = report([(0,"ff210101"),(1,"b04040"),(11,"407f")],
                   [(0,"903c50"),(10,"803c00")])
        self.assertEqual(r["notes"][0]["sounding_ms"], 50)
        self.assertEqual(r["warnings"][0]["port"], 1)

    def test_running_status_sysex_and_meta(self):
        base = [(0,"c000"),(1,"01"),(1,"d001"),(3,"02"),(4,"f0037e7ff7"),
                (5,"ff01026162"),(8,"903c50"),(10,"3c00")]
        r = report(base)
        self.assertEqual(r["notes"][0]["key_ms"], 10)
        self.assertEqual(r["events"]["T1E8"]["data"][-1], 0x90)
        for reset in ("ff0100", "f701f7"):
            with self.assertRaises(MidiError):
                report([(0,"903c40"),(1,reset),(2,"3c00")])

    def test_rejects_truncated_events_type2_smpte_and_bad_vlq(self):
        blob = make_midi([[(0,"903c40"),(2,"ff2f00")]])
        invalid = [blob[:-1], blob[:9]+b"\x02"+blob[10:], blob[:12]+b"\xe7\x28"+blob[14:],
                   blob[:22]+b"\x80"*4+blob[26:], blob.replace(b"\xff\x2f\x00", b"\xff\x51\x00")]
        for data in invalid:
            with self.subTest(data=data.hex()), self.assertRaises(MidiError):
                analyze(data)

    def test_simultaneous_cross_track_sustain_and_release(self):
        notes = [(0,"903c50"),(240,"803c00")]
        pedal = [(240,"b04040"),(480,"4000")]
        first = report(notes, pedal, ppqn=480)
        second = report(pedal, notes, ppqn=480)
        self.assertEqual([r["notes"][0]["sounding_ms"] for r in (first,second)], [250,500])
        self.assertEqual([r["notes"][0]["alternate"]["sounding_ms"] for r in (first,second)], [500,250])
        for r in (first,second):
            issue = next(w for w in r["warnings"] if w["code"] == "cross_track_tie")
            self.assertEqual((issue["reason"], issue["tick"]), ("pedal_and_release", 240))
            self.assertEqual({r["events"][e]["kind"] for e in issue["events"]}, {"cc","off"})
        independent = report(notes, [(240,"b14040"), (480,"4100")], ppqn=480)
        self.assertFalse(any(w["code"]=="cross_track_tie" for w in independent["warnings"]))

    def test_format0_zero_duration_and_export(self):
        r = report([(0,"903c20"),(0,"3c00")])
        self.assertEqual((r["format"],r["notes"][0]["sounding_ms"]), (0,0))
        for fmt in ("json","csv","svg","text"):
            out = io.StringIO()
            write(r, fmt, out)
            output = out.getvalue()
            if fmt == "json":
                self.assertEqual(json.loads(output), r)
            if fmt == "csv":
                self.assertEqual(list(csv.DictReader(io.StringIO(output)))[0]["key_ms"], "0.0")
            if fmt == "svg":
                self.assertEqual(ElementTree.fromstring(output).tag, "{http://www.w3.org/2000/svg}svg")

    def test_cli_failure_no_partial_stdout(self):
        p = subprocess.run([sys.executable,"-B",str(ROOT/"pedal_ledger.py"),str(ROOT/"smf.py")],
                           capture_output=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stdout, b"")
        self.assertIn(b"MThd", p.stderr)


if __name__ == "__main__":
    unittest.main()
