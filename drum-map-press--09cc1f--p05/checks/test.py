import contextlib
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "samples"))
from drum_map import main, mapping_csv
from smf import parse, Meter, InvalidMidi
from audit import run
from make_samples import track, score

EOT = bytes.fromhex("ff2f00")

def smf(*rows):
    tracks = [track(r + [(r[-1][0] if r else 0, EOT)]) for r in rows]
    return struct.pack(">4sIHHH", b"MThd", 6, int(len(rows) > 1), len(rows), 120) + b"".join(tracks)

def note(tick, key, vel, status=0x99):
    return tick, bytes([status, key, vel])

def scan(data, mapping=None):
    _, ppqn, tracks = parse(data)
    return run(ppqn, tracks, 1, 10, {42: 44} if mapping is None else mapping)[0]

def cli(*args):
    with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
        code = main([str(x) for x in args])
    return code, out.getvalue(), err.getvalue()


class VoiceTests(unittest.TestCase):
    def test_poly_pressure_follows_key_without_changing_other_messages(self):
        data = smf([note(0,42,100), note(4,42,77,0xA9), (5,bytes([42,23])),
                    note(6,42,88,0xA4), (7,bytes([0xD9,51])),note(9,42,0)],
                   [note(3,70,39,0xA9)])
        _, q, tr = parse(data)
        report, patches = run(q,tr,1,10,{42:44})
        self.assertEqual(report["issues"], [])
        new = bytearray(data)
        for pos, key in patches:
            new[pos] = key
        _, _, out = parse(new)
        self.assertEqual([list(e.data) for e in out[0]], [[44,100],[44,77],[44,23],
                                                          [42,88],[51],[44,0],[]])
        self.assertEqual([e.data for e in out[1]], [e.data for e in tr[1]])
        self.assertEqual(report["keys"][0]["poly_pressure"], 2)
        identity, patches = run(q,tr,1,10,{42:42})
        self.assertEqual(identity["status"], "ready")
        self.assertTrue(all(data[pos] == key for pos,key in patches))

    def test_pressure_only_and_unsafe_merge(self):
        report = scan(smf([note(5,45,60,0xA9)]))
        self.assertEqual(report["issues"][0]["kind"], "unmapped")
        self.assertEqual(report["issues"][0]["events"], 1)
        report = scan(smf([note(0,42,100),note(5,44,60,0xA9),note(20,42,0)]),
                      {42:40,44:40})
        self.assertEqual(report["issues"][0]["kind"], "pressure-cross-key")
        report = scan(smf([note(0,42,100),note(20,42,0)],[note(5,42,60,0xA9)]))
        self.assertEqual(report["issues"][0]["kind"], "external-pressure-left-behind")

    def test_adjacent_vs_overlap(self):
        for mode, expected in [(dict(), []), (dict(overlap=True), [92]), (dict(reverse=True), [120])]:
            _, q, tr = parse(score(**mode))
            report, _ = run(q, tr, 2, 10, {24:36, 26:38, 42:42, 44:42})
            self.assertEqual([r["tick"] for r in report["issues"]], expected)
            self.assertEqual(sum(r["pairs"] for r in report["keys"]), 25)

    def test_foreign_track_same_channel(self):
        a = [note(0,42,100), note(20,42,0)]
        for tick, hazard in [(19, True), (20, True), (21, False)]:
            b = [note(tick,44,100), note(40,44,0)]
            self.assertEqual(bool(scan(smf(a,b))["issues"]), hazard)
        orphan = scan(smf(a,[note(10,44,0)]))
        self.assertEqual(orphan["issues"][0]["kind"], "external-orphan-off")

    def test_new_port_other_channel(self):
        a = [note(0,42,100), note(20,42,0)]
        b = [(0,bytes.fromhex("ff210101")),note(0,44,100),note(40,44,0)]
        c = [note(0,44,100,0x94), note(40,44,0,0x94)]
        self.assertEqual(scan(smf(a,b,c))["issues"], [])

    def test_malformed_pairs_and_missing_map(self):
        report = scan(smf([note(0,45,0), note(1,42,90)]))
        self.assertEqual({i["kind"] for i in report["issues"]}, {"orphan-off","unclosed-on","unmapped"})

    def test_no_hits_and_repeated_source(self):
        self.assertEqual(scan(smf([]))["issues"][0]["kind"], "empty-selection")
        rep = scan(smf([note(1,42,99),note(3,42,60),note(4,42,0),note(6,42,0)]))
        self.assertEqual(rep["issues"][0]["hits"][0]["off_tick"], 4)

    def test_meter_and_sysex(self):
        data = smf([(0,bytes.fromhex("f0030102f7")),(360,bytes.fromhex("ff580403031808")),
                    note(420,42,100), note(430,42,0)])
        _, q, tr = parse(data)
        meter = Meter(q, tr[0])
        self.assertEqual([meter.at(n) for n in (359,360,420,421,540)],
                         ["1:3+119","2:1+0","2:2+0","2:2+1","3:1+0"])

    def test_reject_truncated_bad_lengths_and_smpte(self):
        score0 = smf([note(0,42,90), note(1,42,0)])
        for broken in [score0[:-1], score0[:12]+b"\xe7\x28"+score0[14:],
                       smf([(0,b"\x42\x10")]),smf([(0,b"\x99\x80\x10")]),
                       smf([(0,b"\xff\x58\x01\x00")])]:
            with self.assertRaises(InvalidMidi):
                parse(broken)

    def test_running_status_after_sysex_invalid(self):
        with self.assertRaises(InvalidMidi):
            parse(smf([note(0,42,80),(3,b"\xf7\x01\xf7"),(4,bytes([42,0]))]))

    def test_outputs_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            src, out, report = d/"in.mid", d/"out.mid", d/"audit.json"
            src.write_bytes(score(overlap=True))
            args = ["convert",src,"--track",2,"--channel",10,"--output",out,"--map"]
            blocked, printed, _ = cli(*args,ROOT/"samples/merged.csv","--report",report)
            self.assertEqual(blocked,2)
            self.assertFalse(out.exists())
            self.assertEqual(json.loads(printed),json.loads(report.read_bytes()))
            self.assertEqual(cli(*args,ROOT/"samples/separate.csv")[0],0)
            raw, done = src.read_bytes(), out.read_bytes()
            self.assertEqual(len(raw),len(done))
            self.assertEqual(sum(x!=y for x,y in zip(raw,done)),18)
            self.assertEqual(cli(*args,ROOT/"samples/separate.csv")[0],1)
            self.assertEqual(out.read_bytes(),done)
            self.assertEqual(cli("convert",src,"--track",2,"--channel",10,"--output",src,"--map",ROOT/"samples/separate.csv")[0],1)
            self.assertEqual(src.read_bytes(),raw)
            out.unlink()
            self.assertEqual(cli(*args,ROOT/"samples/separate.csv","--report",out)[0],1)
            self.assertFalse(out.exists())

    def test_csv_and_selection_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"map.csv"
            for text in ["source,target\n42,128","source,target\n42,3\n42,2",
                         "source,source\n42,12","source,target\n42","source,target\n42,2,x"]:
                path.write_text(text)
                with self.assertRaises(ValueError):
                    mapping_csv(path)
            path.write_text("source,target\n42,2")
            code, _, _ = cli("audit",ROOT/"samples/adjacent.mid","--channel",0,"--track",2,"--map",path)
            self.assertEqual(code,1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
