import csv
from datetime import datetime, timedelta, timezone
import io
from itertools import product
import json
import struct
import subprocess
import sys
import unittest
from zoneinfo import ZoneInfo

import demo
from lens import read_log, solve
from tzif import Candidate, EPOCH, US, Zone, civil_us, stamp

LORD = Zone("Australia/Lord_Howe", demo.sample("Australia/Lord_Howe"))
APIA = Zone("Pacific/Apia", demo.sample("Pacific/Apia"))

def rows(*times):
    return [(str(n), t, civil_us(t)) for n, t in enumerate(times)]

def custom(times, indices, types, tail=""):
    names = b""
    tt = b""
    for offset, abbr in types:
        tt += struct.pack(">iBB", offset, 0, len(names))
        names += abbr.encode() + b"\0"
    head = b"TZif2" + bytes(15) + struct.pack(">6I", 0, 0, 0, len(times), len(types), len(names))
    return b"".join(head + struct.pack(">" + fmt*len(times), *times) + bytes(indices) + tt + names
                    for fmt in ("i", "q")) + b"\n" + tail.encode() + b"\n"

class SequenceTests(unittest.TestCase):
    def test_global_pruning(self):
        data = rows("2024-04-07T01:55","2024-04-07T01:35")
        r = solve(LORD, data, "strict")
        self.assertEqual(r["witnesses"], [{"name":"only","utc":["2024-04-06T14:55:00Z","2024-04-06T15:05:00Z"]}])
        self.assertEqual([[c["viable"] for c in e["candidates"]] for e in r["events"]], [[True,False],[False,True]])

    def test_half_hour_and_date_line_gaps(self):
        for zone, time in [(LORD,"2024-10-06T02:15"),(APIA,"2011-12-30T12:00")]:
            self.assertEqual(solve(zone, rows(time), "strict")["conflict"]["cause"], "gap")

    def test_half_open_subseconds(self):
        local = rows("2024-04-07T01:29:59.999999","2024-04-07T01:30","2024-04-07T01:59:59.999999","2024-04-07T02:00")
        self.assertEqual([len(LORD.invert(t)[0]) for _,_,t in local], [1,2,2,1])

    def test_equality_policy(self):
        same = rows(*["2024-04-07T01:45"]*3)
        strict = solve(LORD, same, "strict")
        self.assertEqual(strict["conflict"]["row"],3)
        self.assertEqual(strict["conflict"]["cause"],"order")
        relaxed = solve(LORD, same, "nondecreasing")
        self.assertEqual(relaxed["fork_rows"],[1,2,3])

    def test_three_way_rollback(self):
        data = custom([0,1800,1000000], [1,2,2], [(7200,"A"),(3600,"B"),(0,"C")])
        zone = Zone("two consecutive rollbacks", data)
        r = solve(zone, rows("1970-01-01T01:15"), "strict")
        self.assertEqual([c["offset_seconds"] for c in r["events"][0]["candidates"]], [7200,3600,0])

    def test_unknown_after_empty_footer(self):
        zone = Zone("truncated", custom([0],[1],[(0,"GMT"),(0,"-00")]))
        self.assertEqual(solve(zone,rows("1970-01-03T00:00"),"strict")["status"],"unknown-coverage")
        self.assertEqual(solve(zone,rows("1969-12-01T00:00"),"strict")["status"],"unique")

    def test_unknown_cannot_mask_a_known_contradiction(self):
        data = demo.sample("Australia/Lord_Howe")
        zone = Zone("truncated Lord Howe", data[:data.rindex(b"\n",0,-1)] + b"\n\n")
        for inputs, cause, row in [
            (["2024-10-06T02:15","2099-01-01T00:00"],"gap",1),
            (["2020-01-02T00:00","2020-01-01T00:00","2099-01-01T00:00"],"order",2),
            (["2099-01-01T00:00","2024-10-06T02:15"],"gap",2),
        ]:
            result = solve(zone, rows(*inputs), "strict")
            self.assertEqual(result["status"],"none")
            self.assertEqual((result["conflict"]["row"],result["conflict"]["cause"]),(row,cause))
            self.assertEqual(result["paths"],{"count":0,"exact":True})

    def test_many_paths_saturate(self):
        from unittest.mock import patch
        with patch("lens.COUNT_LIMIT",3):
            r = solve(LORD, rows(*["2024-04-07T01:45"]*4), "nondecreasing")
        self.assertEqual(r["paths"],{"count":4,"exact":False})

    def test_transition_free_and_unspecified(self):
        for name, tail, source in [("LMT","","type-0"),("UTC","UTC0","footer")]:
            z = Zone("constant",custom([],[],[(0,name)],tail))
            self.assertEqual(z.invert(0)[0][0].source,source)
        self.assertEqual(Zone("unknown",custom([],[],[(0,"-00")])).invert(0),([],True))

    def test_future_footer_vs_independent_zoneinfo(self):
        oracle = ZoneInfo.from_file(io.BytesIO(demo.sample("Australia/Lord_Howe")))
        for year in (2042, 2080, 2124):
            for month in (4,10):
                for day in range(1,9):
                    for hour in (1,2):
                        dt = datetime(year,month,day,hour,45)
                        expected = set()
                        for fold in (0,1):
                            utc = dt.replace(tzinfo=oracle,fold=fold).astimezone(timezone.utc)
                            if utc.astimezone(oracle).replace(tzinfo=None) == dt:
                                expected.add(utc.isoformat().replace("+00:00","Z"))
                        candidates, unknown = LORD.invert(civil_us(dt.isoformat()))
                        self.assertFalse(unknown)
                        self.assertEqual({stamp(c.utc) for c in candidates},expected)
                        self.assertTrue(all(c.source == "footer" for c in candidates))

    def test_sequence_against_exhaustive_enumeration(self):
        values = ["2024-04-07T01:25","2024-04-07T01:35","2024-04-07T01:55","2024-04-07T02:05"]
        for times in product(values,repeat=3):
            rc = rows(*times)
            cs = [[stamp(c.utc) for c in LORD.invert(v)[0]] for _,_,v in rc]
            for order in ("strict","nondecreasing"):
                paths = [p for p in product(*cs) if all((a<b if order=="strict" else a<=b) for a,b in zip(p,p[1:]))]
                r = solve(LORD, rc, order)
                self.assertEqual(r["status"], "none" if not paths else "unique" if len(paths)==1 else "multiple")
                self.assertEqual(r["paths"],{"count":len(paths),"exact":True})
                for i,e in enumerate(r["events"]):
                    self.assertEqual({c["utc"] for c in e["candidates"] if c["viable"]},{p[i] for p in paths})
                if paths:
                    self.assertEqual(tuple(r["witnesses"][0]["utc"]),min(paths))
                    self.assertEqual(tuple(r["witnesses"][-1]["utc"]),max(paths))

    def test_cli(self):
        for case,code,status in [("rollback",0,"unique"),("ambiguous",1,"multiple"),("skipped",3,"none")]:
            p = subprocess.run([sys.executable,"-B",str(demo.HERE / "demo.py"),case,"--json"],capture_output=True,text=True)
            self.assertEqual(p.returncode,code,p.stderr)
            self.assertEqual(json.loads(p.stdout)["status"],status)

    def test_csv_errors(self):
        for text in ["x,y\nvalue,error", "event,local\n", "event,local\nx,2024-04-07T01:25Z","event,local\nx,,z"]:
            with self.assertRaises(ValueError):
                read_log(io.StringIO(text))

    def test_invalid_tzif(self):
        for bad in [b"zone",demo.sample("Pacific/Apia")[:-1],custom([3,1],[0,0],[(0,"UTC")]),custom([2],[3],[(0,"UTC")])]:
            with self.assertRaises(ValueError):
                Zone("broken",bad)
