import csv
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from workbook import staff_conflicts
from brevet import Shift, LIMITS, clock_minutes, coverage, instant, kilometers, load, zone
from workbook import duty, exports, local, minutes

E = ROOT / "examples"

def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "main.py"), *map(str, args)],
                          capture_output=True, text=True)

def demo():
    return load(E / "event.json", E / "route.csv", E / "shifts.csv")


class Planning(unittest.TestCase):
    def test_multi_service_conflicts_measure_unique_time(self):
        base = datetime(2026, 7, 7, tzinfo=timezone.utc)
        def shift(a, b, duty):
            return Shift(base + timedelta(minutes=a), base + timedelta(minutes=b), "Sam", duty)
        locations = [SimpleNamespace(id="MILL", shifts=[shift(0, 120, "water"), shift(15, 105, "stamp")]),
                     SimpleNamespace(id="LAKE", shifts=[shift(30, 60, "stamp"), shift(60, 90, "water")]),
                     SimpleNamespace(id="END", shifts=[shift(120, 150, "door")])]
        self.assertEqual(list(staff_conflicts(locations)),
                         [("Sam", "LAKE", "MILL", (base + timedelta(minutes=30)).isoformat(),
                           (base + timedelta(minutes=90)).isoformat(), 60)])

    def test_public_600km_clock_anchors(self):
        _, stations = demo()
        observed = {s.id: [local(t, s.zone) for t in [s.begin, s.end]] for s in stations}
        for id_, dates in {
            "MILL": ["2026-07-06 07:42-04:00", "2026-07-06 11:08-04:00"],
            "JCT": ["2026-07-06 14:14-04:00", "2026-07-07 01:28-04:00"],
            "RIDGE": ["2026-07-06 17:10-04:00", "2026-07-07 07:44-04:00"],
            "FIN": ["2026-07-06 23:48-04:00", "2026-07-07 21:00-04:00"]}.items():
            self.assertEqual(observed[id_], dates)

    def test_modern_calculator_observations(self):
        data = json.loads((ROOT / "evidence/rusa-api.json").read_text())
        for row in data["response"]["CONTROLS"]:
            name = row["CONTROL_NAME"]
            if name in {"Start", "Finish"}:
                continue
            raw, unit = re.fullmatch(r"([.\d]+)\s*(km|miles)", name).groups()
            km = kilometers(raw, "mi" if unit == "miles" else unit)
            o, c = clock_minutes(km, "control", 600)
            def fmt(n):
                return f"+{n // 60}h {n % 60}m"
            self.assertEqual(row["RELATIVE_OPEN"], fmt(o), name)
            if name == "401km":
                # The unified API applies a 27h close to this intermediate control.
                self.assertEqual((fmt(c), row["RELATIVE_CLOSE"]), ("+26h 44m", "+27h 0m"))
            else:
                self.assertEqual(row["RELATIVE_CLOSE"], fmt(c), name)

    def test_boundaries_and_fixed_limits(self):
        for distance, (o, c) in {200:(353,810), 300:(540,1200), 400:(728,1620),
                                 600:(1128,2400), 1000:(1985,4500)}.items():
            self.assertEqual(clock_minutes(distance * 1.01, "finish", distance), (o, c))
        for km, expected in [(20,120),(59,237),(60,240),(61,244),(200,800),(400,1600),(890,3923)]:
            self.assertEqual(clock_minutes(km,"control",1000)[1],expected)
        self.assertEqual(clock_minutes(204,"control",600)[0],360)
        self.assertEqual(clock_minutes(0,"start",200),(0,60))

    def test_coverage_and_staff_identity(self):
        event, stations = demo()
        for s in stations:
            parts = list(coverage(s))
            self.assertEqual(sum(minutes(a,b) for _,a,b in parts), s.close_min - s.open_min)
            self.assertTrue(all(left[2] == right[1] for left,right in zip(parts,parts[1:])))
        mill = stations[1]
        self.assertEqual([(k, minutes(a,b)) for k,a,b in coverage(mill)],
                         [("staffed",78),("gap",30),("staffed",90),("gap",8)])
        jct = stations[3]
        self.assertEqual([(k, minutes(a,b)) for k,a,b in coverage(jct)], [("gap",106),("staffed",568)])
        sheet = duty(event, stations, "JCT")
        self.assertIn("Jules",sheet)
        self.assertIn("Nico",sheet)
        self.assertTrue(all(s.id != "MILL" or s.name not in sheet for s in stations))
        self.assertEqual(list(coverage(stations[2])),[("gap",stations[2].begin,stations[2].end)])

    def test_dst_and_cross_zone(self):
        event, sts = load(E/"fold-event.json",E/"fold-route.csv",E/"fold-shifts.csv")
        self.assertEqual(sts[1].clock_km, 89)
        self.assertEqual(local(sts[0].end,event.zone),"2026-11-01 01:30-05:00")
        self.assertEqual([(k,minutes(a,b)) for k,a,b in coverage(sts[0])],[("staffed",60)])
        ny = zone("America/New_York")
        for invalid in ["2026-11-01T01:30","2026-03-08T02:30","2026-07-06T05:00-05:00"]:
            with self.assertRaises(ValueError):
                instant(invalid,ny)
        with tempfile.TemporaryDirectory() as d:
            event_file = Path(d)/"event.json"
            event_file.write_text(json.dumps(dict(name="Spring",timezone=ny.key,distance_km=200,start="2026-03-08T01:30")))
            route = Path(d)/"route.csv"
            route.write_text((E/"fold-route.csv").read_text().replace("205,km,","205,km,America/Chicago"))
            _, st = load(event_file,route)
            self.assertEqual(local(st[0].end,ny),"2026-03-08 03:30-04:00")
            self.assertEqual(local(st[-1].end,st[-1].zone),"2026-03-08 15:00-05:00")
            self.assertEqual(st[-1].close_min,810)

    def test_operational_inputs_and_revision(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d)/"packet.zip"
            args = [E/"event.json",E/"route.csv","--out",dest,"--shifts"]
            self.assertEqual(cli(*args, E/"shifts.csv").returncode,0)
            initial = dest.read_bytes()
            self.assertEqual(cli(*args, E/"shifts.csv").returncode,0)
            self.assertEqual(dest.read_bytes(),initial)
            bad = cli(*args,E/"invalid-shifts.csv")
            self.assertEqual(bad.returncode,2)
            self.assertIn(":2:",bad.stderr)
            self.assertEqual(dest.read_bytes(),initial)
            corrected = Path(d)/"adjusted.csv"
            corrected.write_text((E/"shifts.csv").read_text().replace("T09:30","T09:00"))
            self.assertEqual(cli(*args, corrected).returncode,0)
            with ZipFile(dest) as z:
                table = list(csv.DictReader(io.StringIO(z.read("coverage.csv").decode())))
                self.assertEqual(sum(int(x["minutes"]) for x in table if x["station"]=="MILL" and x["status"]=="gap"),8)
                self.assertIn("09:00-04:00",z.read("rider-card.txt").decode())
                self.assertIn("8 min uncovered",z.read("station-sheets.txt").decode())

    def test_route_rejections(self):
        with tempfile.TemporaryDirectory() as d:
            raw = (E/"route.csv").read_text()
            for before,after,message in [("MILL,control","DEP,control","duplicate"),
                                        ("603,km,","599,km,","shorter"),("603,km,","721,km,","120%"),
                                        ("199.5,km,","91,km,","increase"),("92,km,","NaN,km,","decimal")]:
                path = Path(d)/"route.csv"
                path.write_text(raw.replace(before,after))
                with self.assertRaisesRegex(ValueError,message):
                    load(E/"event.json",path)

if __name__ == "__main__":
    unittest.main(verbosity=2)
