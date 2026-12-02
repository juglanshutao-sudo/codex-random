import csv
import io
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

from station import load, audit, facility_cuts

ROOT = Path(__file__).parent
J = ROOT / "data/junction"
AQ = ROOT / "data/aquarium"
POLICY = dict(min_width_m=0.8, max_slope=0.083, allow_moving=False)


def run(feed=J, sta="J", close=(), facilities=(), pair=None, policy=POLICY):
    inv, adj = load(feed, sta)
    return audit(inv, adj, close, facilities, policy, pair)


def update(path, condition, fields):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        rows = list(reader)
        names = reader.fieldnames
    for row in rows:
        if condition(row):
            row.update(fields)
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=names)
        writer.writeheader()
        writer.writerows(rows)


class StationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.feed = self.tmp / "feed"
        shutil.copytree(J, self.feed)

    def test_stop_access_values_and_placement(self):
        stops = self.feed / "stops.txt"
        self.assertIsNone(load(self.feed, "J")[0]["nodes"]["A"]["street_access"])
        update(stops, lambda r: r["stop_id"] == "A", {"stop_access": "0"})
        self.assertIs(load(self.feed, "J")[0]["nodes"]["A"]["street_access"], False)
        for identifier, value in [("J", "0"), ("E", "0"), ("H", "1"), ("B1", "0"), ("A", "9")]:
            with self.subTest(identifier=identifier):
                update(stops, lambda r: r["stop_id"] == identifier, {"stop_access": value})
                with self.assertRaisesRegex(ValueError, identifier + ": invalid stop_access"):
                    load(self.feed, "J")
                update(stops, lambda r: r["stop_id"] == identifier, {"stop_access": ""})
        with stops.open("a") as f:
            f.write("Z,Outside,0,,1,,0\n")
        with self.assertRaisesRegex(ValueError, "Z: invalid stop_access"):
            load(self.feed, "J")

    def test_minimal_combinations_and_baselines(self):
        inv, adj = load(J, "J")
        for depth, expected in [(1, []), (2, [["L1", "L2"]]), (3, [["L1", "L2"]])]:
            report = facility_cuts(inv, adj, POLICY, depth)
            rows = {(r["start"], r["end"]): r for r in report["pairs"]}
            self.assertEqual(rows["E", "A"]["minimal_cuts"], expected)
            self.assertEqual(rows["E", "B1"]["minimal_cuts"], [["L3"]])
            self.assertEqual(rows["E", "T"]["baseline"], "no_route")
            self.assertEqual(rows["E", "T"]["minimal_cuts"], [])
        self.assertEqual(report["scenarios"], 7)

    def test_gates_parallel_and_nested_area(self):
        report = run(facilities=["L1"])
        inv = report["inventory"]
        self.assertEqual(inv["targets"], ["A", "B1", "T"])
        self.assertEqual(inv["nodes"]["B1"]["wheelchair_source"], "B")
        cases = {(r["start"], r["end"]): r for r in report["pairs"]}
        inward = cases["E", "A"]["step_free"]
        self.assertEqual(inward["change"], "rerouted")
        self.assertEqual(
            [s["pathway"] for s in inward["after"]["steps"]], ["in", "B-lift"]
        )
        self.assertEqual(inward["after"]["seconds"], 43)
        self.assertIn("in", cases["A", "E"]["step_free"]["after"]["incoming_only"])
        self.assertEqual(
            cases["E", "B1"]["step_free"]["after"]["status"], "conditional"
        )
        closed = run(facilities=["L1", "L2"])
        self.assertEqual(
            closed["changes"]["step_free"]["lost"], [["E", "A"], ["A", "X"]]
        )
        self.assertFalse(closed["changes"]["unrestricted"]["lost"])

    def test_all_128_edge_subsets_and_route_proofs(self):
        # Independent relation closure using set composition and fixture-defined admissible IDs.
        inv, adj = load(J, "J")
        edges = inv["edges"]
        free = {"in", "out", "A-lift", "B-lift", "C-lift"}
        for flags in itertools.product([False, True], repeat=len(edges)):
            closed = {e for e, flag in zip(edges, flags) if flag}
            result = audit(inv, adj, closed, [], POLICY)
            for profile, allowed in [("step_free", free), ("unrestricted", set(edges))]:
                relation = set()
                for key in allowed - closed:
                    edge = edges[key]
                    a, b = edge["start"], edge["end"]
                    relation.add((a, b))
                    if edge["bidirectional"]:
                        relation.add((b, a))
                while True:
                    new = relation | {
                        (a, d) for a, b in relation for c, d in relation if b == c
                    }
                    if new == relation:
                        break
                    relation = new
                for row in result["pairs"]:
                    pair = (row["start"], row["end"])
                    route = row[profile]["after"]
                    self.assertEqual(
                        pair in relation, "steps" in route, (closed, profile, pair)
                    )
                    cursor = pair[0]
                    for step in route.get("steps", []):
                        e = edges[step["pathway"]]
                        self.assertIn(step["pathway"], allowed - closed)
                        self.assertEqual(cursor, step["start"])
                        cursor = step["end"]
                        direction = (
                            (e["end"], e["start"])
                            if step["reverse"]
                            else (e["start"], e["end"])
                        )
                        self.assertEqual(direction, (step["start"], step["end"]))
                        self.assertTrue(not step["reverse"] or e["bidirectional"])
                    if "steps" in route:
                        self.assertEqual(cursor, pair[1])

    def test_historical_feed_facility_pair_and_partial_duration(self):
        r = run(AQ, "place-aqucl", facilities=["925"])
        self.assertEqual(r["closed_pathways"], ["aqucl-000", "aqucl-001"])
        entrance = "door-aqucl-atlanticelev"
        want = {
            (entrance, "70043"),
            (entrance, "70044"),
            ("70043", entrance),
            ("70044", entrance),
        }
        self.assertEqual(set(map(tuple, r["changes"]["step_free"]["lost"])), want)
        row = next(
            x for x in r["pairs"] if x["start"] == entrance and x["end"] == "70043"
        )["step_free"]
        self.assertEqual(
            [s["pathway"] for s in row["before"]["steps"]],
            [
                "aqucl-001",
                "aqucl-111",
                "aqucl-100",
                "aqucl-088",
                "aqucl-004",
                "aqucl-035",
            ],
        )
        self.assertEqual(
            (
                row["before"]["seconds"],
                row["before"]["known_seconds"],
                row["before"]["untimed_edges"],
            ),
            (None, 120, 4),
        )
        self.assertEqual(row["after"]["blocked_frontier"][0]["reasons"], ["closed"])
        one = run(AQ, "place-aqucl", close=["aqucl-001"])
        self.assertEqual(
            set(map(tuple, one["changes"]["step_free"]["lost"])),
            {(entrance, "70043"), (entrance, "70044")},
        )

    def test_unknown_missing_pathways_dangling_and_external_street_access(self):
        (self.feed / "pathways.txt").unlink()
        r = run(self.feed)
        self.assertFalse(r["inventory"]["pathways_file_present"])
        self.assertTrue(
            all(x["step_free"]["before"]["status"] == "unknown" for x in r["pairs"])
        )
        shutil.copy(J / "pathways.txt", self.feed / "pathways.txt")
        with (self.feed / "stops.txt").open("a") as f:
            f.write("U,Surface platform,0,J,1,S,1\n")
        result = run(self.feed, pair=("E", "U"))["pairs"][0]["step_free"]["before"]
        self.assertEqual(result["status"], "unknown")
        self.assertIn("direct_street_access_outside_station_graph", result["reasons"])

    def test_width_slope_explicit_denial_and_degraded_fallback(self):
        result = run(self.feed, policy=dict(POLICY, min_width_m=1.11), pair=("E", "A"))[
            "pairs"
        ][0]["step_free"]["before"]
        self.assertIn("insufficient_width", result["blocked_frontier"][0]["reasons"])
        update(
            self.feed / "pathways.txt",
            lambda r: r["pathway_id"] == "B-lift",
            {"min_width": ""},
        )
        self.assertEqual(
            run(self.feed, facilities=["L1"], pair=("E", "A"))["pairs"][0]["step_free"][
                "change"
            ],
            "downgraded",
        )
        update(
            self.feed / "pathways.txt",
            lambda r: r["pathway_id"] == "in",
            {"pathway_mode": "1", "max_slope": "-.09"},
        )
        report = run(self.feed, pair=("E", "A"))
        self.assertIn(
            "excess_slope",
            report["pairs"][0]["step_free"]["before"]["blocked_frontier"][0]["reasons"],
        )
        update(
            self.feed / "stops.txt",
            lambda r: r["stop_id"] == "E",
            {"wheelchair_boarding": "2"},
        )
        self.assertIn(
            "stop_declares_inaccessible",
            run(self.feed, pair=("E", "A"))["pairs"][0]["step_free"]["before"][
                "blocked_frontier"
            ][0]["reasons"],
        )

    def test_moving_sidewalk_is_conditional_if_enabled(self):
        update(
            self.feed / "pathways.txt",
            lambda r: r["pathway_id"] == "in",
            {"pathway_mode": "3"},
        )
        for enabled, expected in [(False, "no_route"), (True, "conditional")]:
            row = run(
                self.feed, policy=dict(POLICY, allow_moving=enabled), pair=("E", "A")
            )["pairs"][0]
            self.assertEqual(row["step_free"]["before"]["status"], expected)

    def test_shared_entrance_and_boundary_scope(self):
        with (self.feed / "stops.txt").open("a") as f:
            f.write(
                "S2,Other station,1,,1,,\nQ,Shared entrance,2,S2,1,S,\nO,Other hall,3,S2,,S,\n"
            )
        with (self.feed / "pathways.txt").open("a") as f:
            f.write("shared,Q,H,1,1,7,1.2,,,,,\noutside,O,H,1,1,7,1.2,,,,,\n")
        report = run(self.feed)
        self.assertEqual(report["inventory"]["shared_entrances"], ["Q"])
        self.assertEqual(report["inventory"]["excluded_boundary_paths"], ["outside"])
        self.assertEqual(
            next(r for r in report["pairs"] if (r["start"], r["end"]) == ("Q", "A"))[
                "step_free"
            ]["before"]["status"],
            "modeled",
        )

    def test_cli_zip_reload_and_errors(self):
        zipped = self.tmp / "feed.zip"
        with zipfile.ZipFile(zipped, "w") as z:
            for path in self.feed.iterdir():
                z.write(path, path.name)
        cli = [sys.executable, str(ROOT / "station.py"), str(zipped), "J"]
        out = self.tmp / "matrix.json"
        with out.open("w") as f:
            subprocess.run(cli + ["--json", "--close", "A-lift"], stdout=f, check=True)
        self.assertEqual(json.loads(out.read_text()), run(self.feed, close=["A-lift"]))
        for args in [
            ["--close", "invented"],
            ["--close-facility", "missing"],
            ["--pair", "A", "T"],
            ["--max-slope", "nan"],
        ]:
            proc = subprocess.run(cli + args, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn("Traceback", proc.stderr)
        update(
            self.feed / "pathways.txt",
            lambda r: r["pathway_id"] == "out",
            {"is_bidirectional": "1"},
        )
        with self.assertRaisesRegex(ValueError, "invalid pathway mode or direction"):
            run(self.feed)
        update(
            self.feed / "pathways.txt",
            lambda r: r["pathway_id"] == "out",
            {"is_bidirectional": "0", "to_stop_id": "missing"},
        )
        with self.assertRaisesRegex(ValueError, "invalid endpoint"):
            run(self.feed)


if __name__ == "__main__":
    unittest.main()
