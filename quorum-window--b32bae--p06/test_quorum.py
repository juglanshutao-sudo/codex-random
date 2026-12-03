import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from quorum import explain, plan, save
from snapshots import period, snapshot
from timeline import Fact, epoch, evaluate, timeline

ROOT = Path(__file__).parent.resolve()
EXAMPLES = ROOT/"examples"
A = (EXAMPLES/"a.ics").read_text()
B = (EXAMPLES/"b.ics").read_text()
D = "2026-12-03T"


def read(raw, spec=None):
    return snapshot(raw.encode(), "A", "A-1", {"complete": True} if spec is None else spec)


def starts(policy):
    return [w["start_range_inclusive"] for w in policy["windows"] if w["start_range_inclusive"]]


class CalendarTests(unittest.TestCase):
    def test_two_policies_and_candidate(self):
        r = plan(EXAMPLES/"meeting.json")
        self.assertEqual(starts(r["policies"]["strict"]), [[D+"10:05:00Z", D+"10:20:00Z"]])
        self.assertEqual(starts(r["policies"]["lenient"]), [[D+"09:40:00Z", D+"10:20:00Z"]])
        self.assertEqual(explain(r, D+"09:40:00Z", "strict")["blockers"], ["B"])
        self.assertTrue(explain(r, D+"09:40:00Z", "lenient")["available"])
        self.assertTrue(explain(r, D+"10:20:00Z", "strict")["available"])
        with self.assertRaisesRegex(ValueError, "超出"):
            explain(r, D+"10:20:01Z", "strict")

    def test_rfc_folded_list_duration_and_exact_fit(self):
        r = plan(EXAMPLES/"rfc-reply.json")
        self.assertEqual(r["policies"]["strict"]["blocked_seconds"], 5400)
        self.assertEqual(r["sources"][0]["periods"][1]["end"], "1997-07-01T14:30:00Z")
        self.assertEqual(starts(r["policies"]["strict"])[0], ["1997-07-01T08:00:00Z"]*2)
        for duration, seconds in [("P1W",604800),("+P1DT2H30M10S",95410),("PT1S",1)]:
            a,b = period("20261203T090000Z/"+duration)
            self.assertEqual(b-a, seconds)

    def test_external_coverage_and_empty_reply(self):
        lines = [s for s in B.splitlines() if not s.startswith(("DTSTART", "DTEND","FREEBUSY"))]
        raw = "\n".join(lines)
        with self.assertRaisesRegex(ValueError, "缺少覆盖"):
            read(raw)
        facts, records, _ = read(raw, {"complete":True, "external_coverage":{"start": D+"09:20:00Z",
                                "end": D+"10:03:00Z", "reference":"Q12"}})
        rows = timeline(epoch(D+"09:00:00Z"), epoch(D+"11:00:00Z"), ["A"], facts)
        self.assertEqual([r["people"]["A"]["state"] for r in rows], ["unknown","covered","unknown"])
        self.assertEqual(records[0]["coverage_source"], "external/Q12")

    def test_requests_failed_reply_and_malformed_inputs(self):
        for bad in [A.replace("PUBLISH","REQUEST"), B.replace("2.0;Success","3.7;Invalid"),
                    B.replace("2.0;Success","2.9;Truncated"), A.replace("T094000Z","T094000"),
                    A.replace("T094000Z","T114000Z"), A.replace("END:VFREEBUSY","END:VEVENT"),
                    A.replace("FREEBUSY:20261203","FREEBUSY;TZID=LOCAL:20261203"),
                    A.replace("METHOD:PUBLISH","METHOD:PUBLISH\nMETHOD:REQUEST"),
                    A.replace("T094000Z","T091500Z"), A.replace("T094000Z","T090000Z"),
                    A.replace("DTSTART:","DTSTART;TZID=UTC:"),
                    A.replace("METHOD:PUBLISH","METHOD:PUBLISH\nFREEBUSY:19970701T090000Z/PT1H")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                read(bad)
        with self.assertRaisesRegex(ValueError, "完整"):
            read(A, {"complete":False})

    def test_multiple_blocks_and_explicit_free(self):
        body = A.split("BEGIN:VFREEBUSY")[1].split("END:VFREEBUSY")[0]
        extra = body.replace("T090000Z","T110000Z").replace("DTEND:20261203T110000Z","DTEND:20261203T120000Z").replace(
            "FREEBUSY:20261203T091500Z/20261203T094000Z","FREEBUSY;FBTYPE=FREE:20261203T110000Z/PT30M")
        raw = A.replace("END:VCALENDAR","BEGIN:VFREEBUSY"+extra+"END:VFREEBUSY\nEND:VCALENDAR")
        facts, _, _ = read(raw)
        rows = timeline(epoch(D+"10:59:45Z"), epoch(D+"11:40:00Z"), ["A"], facts)
        self.assertEqual([r["people"]["A"]["state"] for r in rows], ["covered","free","covered"])
        self.assertEqual(starts(evaluate(rows,2415,"strict")), [[D+"10:59:45Z"]*2])

    def test_overlap_evidence_counts_and_zero_intersection(self):
        facts = [Fact("A","covered","source1",0,10),Fact("A","covered","source2",5,20),
                 Fact("A","tentative","t",2,13),Fact("A","free","f",4,11),Fact("A","busy","h",4,7),
                 Fact("B","covered","source3",3,20),Fact("B","busy","b",4,7)]
        rows = timeline(0,20,["A","B"],facts)
        row = next(r for r in rows if epoch(r["start"]) == 5)
        self.assertEqual(row["people"]["A"]["evidence"],{"covered":["source1","source2"],"free":["f"],"tentative":["t"],"busy":["h"]})
        self.assertEqual(row["people"]["A"]["state"],"busy")
        result = evaluate(rows,3,"lenient")
        self.assertEqual(result["blocked_seconds"],6)
        self.assertIn(["A","B"], [c["blockers"] for c in result["excluded"]])
        zero = timeline(0,20,["A","B"],[Fact("A","covered","x",0,10),Fact("B","covered","y",10,20)])
        self.assertEqual(evaluate(zero,1,"lenient")["windows"],[])
        self.assertEqual(evaluate(timeline(0, 20, ["A","B","C"], facts), 2, "lenient")["windows"], [])

    def test_fragments_through_manifest(self):
        r = plan(EXAMPLES/"fragments.json")
        self.assertEqual(len(r["sources"]),4)
        self.assertEqual(starts(r["policies"]["strict"]),[[D+"10:15:15Z",D+"10:35:00Z"]])
        self.assertEqual(starts(r["policies"]["lenient"])[0],[D+"09:40:00Z",D+"09:50:20Z"])
        self.assertEqual(explain(r,D+"09:30:00Z","lenient")["blockers"],["A","B"])
        self.assertEqual(r["timeline"][-1]["people"]["B"]["state"],"unknown")

    def test_random_differential_every_second(self):
        rng = random.Random(7101)
        for case in range(180):
            facts = []
            dur = rng.randint(1,8)
            for p in "AB":
                for idx in range(rng.randint(0,12)):
                    start = rng.randrange(40)
                    end = rng.randrange(start+1,42)
                    kind = rng.choice(["covered","busy","tentative","free"])
                    # All input periods have a matching coverage declaration.
                    facts.append(Fact(p,"covered", f"c{idx}",start,end))
                    if kind != "covered":
                        facts.append(Fact(p,kind,f"t{idx}",start,end))
            rows = timeline(0,41,"AB",facts)
            for policy in ("strict","lenient"):
                calc = set()
                for a,b in starts(evaluate(rows,dur,policy)):
                    calc.update(range(epoch(a),epoch(b)+1))
                # Independent exhaustive feasibility, without timeline or policy helpers.
                forbidden = {"busy","tentative"} if policy=="strict" else {"busy"}
                free = []
                for t in range(41):
                    possible = True
                    for p in "AB":
                        here = {f.kind for f in facts if f.person==p and f.start<=t<f.end}
                        possible &= "covered" in here and not bool(forbidden & here)
                    free.append(possible)
                expected = {i for i in range(42-dur) if all(free[i:i+dur])}
                self.assertEqual(calc, expected, (case,policy))

    def test_saved_report_reopen_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/"result.json"
            def run(*args):
                return subprocess.run([sys.executable,"-B",str(ROOT/"quorum.py"),*map(str,args)],capture_output=True,text=True)
            self.assertEqual(run("plan",EXAMPLES/"meeting.json","--save",dest).returncode,0)
            raw = dest.read_text()
            tampered = json.loads(raw)
            tampered["timeline"] = []
            broken = Path(tmp)/"broken.json"
            save(broken,tampered)
            self.assertEqual(run("explain",broken,D+"09:40:00Z").returncode,2)
            self.assertNotIn("mailto",raw)
            self.assertNotIn(".ics",raw)
            self.assertEqual(run("plan",EXAMPLES/"meeting.json","--save",dest).returncode,2)
            self.assertEqual(raw,dest.read_text())
            self.assertEqual(run("show",dest).stdout,run("plan",EXAMPLES/"meeting.json").stdout)
            inspected = run("explain",dest,D+"09:40:00Z","--policy","lenient")
            self.assertTrue(json.loads(inspected.stdout)["available"])
            inp = json.loads((EXAMPLES/"meeting.json").read_text())
            inp["people"]["A"][0]["file"] = "absent.ics"
            p = Path(tmp)/"input.json"
            save(p,inp)
            new = Path(tmp)/"new.json"
            self.assertEqual(run("plan",p,"--save",new).returncode,2)
            self.assertFalse(new.exists())
            self.assertEqual(run("plan",EXAMPLES/"meeting.json","--save",new).returncode,0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
