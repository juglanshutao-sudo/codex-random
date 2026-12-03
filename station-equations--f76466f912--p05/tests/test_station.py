import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from alignment import Alignment, InputError, label, load, number, station

ROUTE = ROOT / "examples/missouri.json"


def cli(*args, route=ROUTE):
    return subprocess.run([sys.executable, str(ROOT / "station.py"), str(route), *args],
                          capture_output=True, encoding="utf-8", check=False)


class EquationTests(unittest.TestCase):
    def setUp(self):
        self.route = load(ROUTE)

    def test_published_equation(self):
        sides = self.route.forward(number("60.3"))
        self.assertEqual([(s['station'], s['side']) for s in sides],
                         [("185+60.3", "BK"), ("185+24.7", "AH")])
        hits = self.route.inverse(station("185+40", 100))
        self.assertEqual(list(hits), [number("40"), number("75.6")])
        self.assertEqual(max(hits)-min(hits), number("35.6"))

    def test_endpoint_distances(self):
        out = self.route.run("distance", "185+40", "185+50", "S02", "S01")
        self.assertEqual((out[0]["signed"], out[0]["distance"]), ("-25.6", "25.6"))
        all_pairs = self.route.run("distance", "185+40", "185+50")
        self.assertEqual([r["signed"] for r in all_pairs], ["10", "45.6", "-25.6", "10"])
        self.assertTrue(all(r["status"] == "ambiguous" for r in all_pairs))

    def test_boundaries_and_global_gap(self):
        self.assertEqual(self.route.run("inverse", "187+00")[0]["status"], "no_match")
        joined = self.route.run("inverse", "189+50")
        self.assertEqual([(r['status'], r['raw'], r['side']) for r in joined],
                         [("unique","200.3","BK"), ("unique","200.3","AH")])
        self.assertEqual(self.route.forward(0)[0]['side'], "start")
        self.assertEqual(self.route.forward(self.route.length)[0]['side'], "end")
        self.assertEqual(self.route.run("distance", "187+00", "185+40")[0]["detail"],
                         "start endpoint has no match")

    def test_forward_then_reverse_tick_grid(self):
        metric = load(ROOT / "examples/metric.json")
        for raw in (0, 1, 4_000_002, 4_000_003, 4_000_004, 15_999_999, 16_000_007):
            for witness in metric.forward(raw):
                self.assertIn(raw, metric.inverse(station(witness["station"], 1000), witness["section"]))
        self.assertEqual(metric.forward(metric.length)[0]["station"], "-0+000.000003")

    def test_station_formats(self):
        for interval in (100, 1000):
            for raw in (0, 1, -1, 123_000_001, -123_000_001):
                self.assertEqual(station(label(raw, interval), interval), raw)
        for invalid in ("1e2", "1+100", "1+.5", "0+03.0000001", 1, "NaN", "１２"):
            with self.subTest(invalid=invalid), self.assertRaises(InputError):
                station(invalid, 100)

    def test_route_errors(self):
        for key, val in [("back","185+61"), ("raw","250.3"), ("raw","0"),
                         ("raw",5.2), ("direction","sideways")]:
            data = json.loads(ROUTE.read_text())
            data["equations"][0][key] = val
            with self.subTest(key=key), self.assertRaisesRegex(InputError,"equation 1"):
                Alignment(data)

    def test_georgia_drawing_example(self):
        # Georgia DOT Basic Highway Plan Reading, ch. 6, 550+00 BK = 2+00 AH.
        route = Alignment(dict(name="Georgia example", unit="ft", interval=100, length="200",
                               start="549+00", direction="inc",
                               equations=[dict(raw="100", back="550+00", ahead="2+00", direction="inc")]))
        self.assertEqual(route.forward(number("150"))[0]["station"], "2+50")
        self.assertEqual(route.run("distance", "549+50", "2+50")[0]["distance"], "100")

    def test_cli_field_order(self):
        result = cli("batch", str(ROOT / "examples/work-order.csv"))
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = list(csv.DictReader(io.StringIO(result.stdout)))
        self.assertEqual(len(rows), 14)
        gap = next(r for r in rows if r["id"] == "gap")
        self.assertEqual((gap["status"], gap["input_value"]), ("no_match","187+00"))
        self.assertTrue(all(r["unit"] == "ft" for r in rows))

    def test_invalid_batch_has_no_partial_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            order = Path(tmp, "bad.csv")
            order.write_text("id,kind,value,end,section,end_section\na,forward,1,,,\nb,inverse,1+100,,,\n")
            out = cli("batch", str(order))
            self.assertEqual((out.returncode, out.stdout), (2, ""))
            self.assertIn("line 3, b", out.stderr)

    def test_unknown_section_outside_route_and_duplicate_json_fields(self):
        for args in (("forward","-1"), ("inverse","185+40","--section","S44")):
            cmd = cli(*args)
            self.assertEqual(cmd.returncode, 2, cmd)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "duplicate.json")
            path.write_text('{"name":"one","name":"two"}')
            self.assertIn("duplicate JSON field", cli("inspect", route=path).stderr)

    def test_an_apparent_local_gap_is_filled_elsewhere(self):
        route = Alignment(dict(name="Recovered labels", unit="m", interval=1000, length="30",
                               start="0", direction="inc", equations=[
                                   dict(raw="10",back="10",ahead="20",direction="inc"),
                                   dict(raw="20",back="30",ahead="20",direction="dec")]))
        self.assertEqual(list(route.inverse(number("15"))), [number("25")])


if __name__ == "__main__":
    unittest.main()
