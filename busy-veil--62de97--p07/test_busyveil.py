import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import busyveil as bv

HERE = Path(__file__).resolve().parent
SAMPLE = (HERE / "examples/team.ics").read_bytes()
U = bv.utc_stamp


class VeilTests(unittest.TestCase):
    def test_reopen_release_strict_shape_and_clipping(self):
        lo, hi = U("20261102T140000Z"), U("20261102T180000Z")
        merged = bv.clip_union(bv.intervals(SAMPLE), lo, hi)
        raw = bv.render(merged, lo, hi)
        lines = raw.decode("ascii").split("\r\n")
        self.assertNotIn("PRIVATE-CANARY", str(raw))
        self.assertEqual([s for s in lines if s.startswith("FREEBUSY:")],
                         ["FREEBUSY:20261102T140000Z/20261102T163000Z"])
        self.assertEqual({s.split(":")[0] for s in lines}, {"","BEGIN","END","VERSION","PRODID","UID","DTSTAMP","FREEBUSY","DTSTART","DTEND"})
        self.assertLessEqual(max(map(len,lines)),75)
        self.assertFalse(raw.replace(b"\r\n", b"").count(b"\n"))
        self.assertNotEqual(raw, bv.render(merged,lo,hi))

    def test_all_day_spring_transition(self):
        a, day = bv.time_value(({"VALUE":"DATE"},"20260308"),bv.zone("America/New_York"))
        self.assertEqual(bv.fmt(a),"20260308T050000Z")
        event = {"DTSTART":({"VALUE":"DATE"},"20260308"),"UID":({},"a"),"DTSTAMP":({},"20260101T000000Z")}
        a, b = bv.event_interval(event,set(),bv.zone("America/New_York"))
        self.assertEqual((b-a).total_seconds(),23*3600)

    def test_local_gap_fold_and_floating(self):
        for v in ("20260308T023000","20261101T013000"):
            with self.assertRaises(bv.CalendarError):
                bv.time_value(({"TZID":"America/New_York"},v),None)
        with self.assertRaises(bv.CalendarError):
            bv.time_value(({},"20260101T000000"),None)

    def test_general_union_against_tick_set(self):
        from datetime import timedelta
        from random import Random
        rng = Random(18)
        origin = U("20260101T000000Z")
        at = lambda i: origin+timedelta(seconds=i)
        for _ in range(500):
            pairs = [sorted(rng.sample(range(25),2)) for _ in range(rng.randrange(12))]
            m = bv.clip_union([(at(a),at(b)) for a,b in pairs],at(5),at(20))
            actual = {i for i in range(25) if any(a<=at(i)<b for a,b in m)}
            self.assertEqual(actual,{i for i in range(5,20) if any(a<=i<b for a,b in pairs)})
            self.assertTrue(all(x[1]<y[0] for x,y in zip(m,m[1:])))

    def test_reject_semantics_conflicts(self):
        for replacement in [b"RDATE:20260101T000000Z",b"EXDATE:20260101T000000Z",
                            b"RECURRENCE-ID:20260101T000000Z", b"STATUS:PRIVATE-CANARY",
                            b"DURATION:PT3H", b"BEGIN:VALARM", b"X-PRIVATE-CANARY:any"]:
            with self.subTest(replacement=replacement), self.assertRaises(bv.CalendarError) as e:
                bv.intervals(SAMPLE.replace(b"SUMMARY:PRIVATE-CANARY payroll discussion",replacement))
            self.assertNotIn("CANARY",str(e.exception))
        for data in (SAMPLE.replace(b"CANARY-2",b"CANARY-1"),SAMPLE.split(b"END:VCALENDAR")[0]):
            with self.assertRaises(bv.CalendarError): bv.intervals(data)

    def test_bad_cli_preserves_output_and_hides_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"output"
            out.write_bytes(b"prior artifact")
            p = subprocess.run([sys.executable,str(HERE/"busyveil.py"),str(HERE/"examples/unsupported.ics"),str(out),
                                "--from","20261102T120000Z","--until","20261104T000000Z"],capture_output=True)
            self.assertEqual(p.returncode,2)
            self.assertNotIn(b"SECRET",p.stderr)
            self.assertEqual(out.read_bytes(),b"prior artifact")


if __name__ == "__main__":
    unittest.main()
