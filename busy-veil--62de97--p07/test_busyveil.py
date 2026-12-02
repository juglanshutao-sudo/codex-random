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

    def test_equivalent_duration_and_dst_nominal_day(self):
        self.assertEqual(bv.intervals(SAMPLE),bv.intervals(SAMPLE.replace(
            b"DTEND:20261102T163000Z",b"DURATION:PT90M")))
        event = {"UID":({}, "test"), "DTSTAMP":({}, "20260101T000000Z"),
                 "DTSTART":({"TZID": "America/New_York"}, "20260307T120000")}
        for duration, hours in [("P1D",23),("PT24H",24),("P1DT2H",25),("P1W",167)]:
            with self.subTest(duration=duration):
                a,b=bv.event_interval(dict(event,DURATION=({},duration)),set(),None)
                self.assertEqual((b-a).total_seconds(),hours*3600)
        event["DTSTART"]=({"VALUE":"DATE"},"20261031")
        z=bv.zone("America/New_York")
        a,b=bv.event_interval(dict(event,DURATION=({},"P2D")),set(),z)
        self.assertEqual((b-a).total_seconds(),49*3600)
        for bad in ["PT24H","+PT0S","-P1D","P1DT","P1W1D","P"]:
            with self.assertRaises(bv.CalendarError):
                bv.event_interval(dict(event,DURATION=({},bad)),set(),z)

    def test_grid_spans_contain_all_occupied_seconds(self):
        from datetime import timedelta
        lo,hi=U("20261102T140300Z"), U("20261102T160700Z")
        spans=[(lo-timedelta(hours=3),lo), # ends at window start
               (U("20261102T145400Z"),U("20261102T145900Z")),
               (U("20261102T150100Z"),U("20261102T150400Z")),
               (U("20261102T155900Z"),hi+timedelta(hours=1))]
        rounded=bv.clip_union(spans,lo,hi,15)
        self.assertEqual([(bv.fmt(a),bv.fmt(b)) for a,b in rounded],
                         [("20261102T144500Z","20261102T151500Z"),
                          ("20261102T154500Z","20261102T160700Z")])
        for a,b in bv.clip_union(spans,lo,hi):
            self.assertTrue(any(ra<=a and b<=rb for ra,rb in rounded))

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
