from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from bounds import Edge, propagate, trace
from chronicle import audit, person_text
from gedread import date_bounds, ordinal

ROOT = Path(__file__).resolve().parent
SAMPLE = (ROOT / "examples/river-register.ged").read_text()


def dates(value):
    lo, hi, kind = date_bounds(value)
    return ordinal(lo), ordinal(hi), kind


class Dates(unittest.TestCase):
    def test_partial_and_inclusive(self):
        table = {
            "1900": ("1900-01-01", "1900-12-31"),
            "GREGORIAN FEB 2000": ("2000-02-01", "2000-02-29"),
            "BEF FEB 1900": (None, "1900-02-28"),
            "AFT 29 FEB 2000": ("2000-02-29", None),
            "BET 1899 AND JAN 1900": ("1899-01-01", "1900-01-31"),
            "1 JAN 1": ("0001-01-01", "0001-01-01")}
        for raw, (lo, hi) in table.items():
            with self.subTest(raw=raw):
                self.assertEqual(dates(raw), (lo, hi, None))

    def test_unsupported_and_invalid(self):
        for raw in ("29 FEB 1900", "0000", "JULIAN 9 JUL 1680", "BET 1910 AND 1900",
                    "1731/32", "FROM 1900 TO 1920", "ABT 1770", "CAL 1840", "EST 1800",
                    "32 DEC 1999", "公元一九〇〇", "", "44 BCE"):
            with self.subTest(raw=raw):
                lo, hi, code = dates(raw)
                self.assertEqual((lo, hi), (None, None))
                self.assertTrue(code)


class Genealogy(unittest.TestCase):
    def test_cited_multigeneration_witness(self):
        report = audit(SAMPLE)
        self.assertEqual([i["day_gap"] for i in report["conflicts"]], [276, 1])
        issue = report["conflicts"][0]
        self.assertEqual(issue["scope"], "family-model")
        self.assertEqual([(report["edges"][i]["left"], report["edges"][i]["right"]) for i in issue["path"]],
                         [("@I1@.BIRT", "@I2@.BIRT"), ("@I2@.BIRT", "@I3@.BIRT")])
        claim = report["events"][issue["origin"]]["assertions"][0]
        self.assertIn("AFT 1932", SAMPLE.splitlines()[claim["date_line"]-1])
        self.assertEqual(claim["sources"][0]["pages"], ["码头簿·第三叶"])
        self.assertIn("1931-03-31", person_text(report, "@I2@"))

    def test_overlapping_claims(self):
        r = audit(SAMPLE)
        self.assertEqual(r["events"]["@I6@.BIRT"]["observed_upper"], "1910-12-31")
        self.assertEqual(r["events"]["@I6@.BIRT"]["upper"], "1905-12-31")
        self.assertFalse(any(i["origin"].startswith("@I6@") for i in r["conflicts"]))

    def test_unknown_candidate_opens_hull(self):
        r = audit("0 @x@ INDI\n1 BIRT\n2 DATE ABT 1900\n1 BIRT\n2 DATE 1910\n1 DEAT\n2 DATE 1890")
        self.assertFalse(r["conflicts"])
        self.assertIsNone(r["events"]["@x@.BIRT"]["observed_lower"])

    def test_negative_controls(self):
        self.assertFalse(audit((ROOT/"examples/same-day.ged").read_text())["conflicts"])
        for replacement in ("2 PEDI FOSTER", "2 PEDI ADOPTED", "2 PEDI SEALING",
                            "2 PEDI OTHER", "", "2 PEDI BIRTH\n2 STAT CHALLENGED",
                            "2 PEDI BIRTH\n2 STAT DISPROVEN"):
            with self.subTest(replacement=replacement):
                r = audit(SAMPLE.replace("2 PEDI BIRTH", replacement, 1))
                self.assertEqual([i["scope"] for i in r["conflicts"]], ["individual"])

    def test_duplicate_and_dangling_links(self):
        for extra, code in [("0 @I2@ INDI", "duplicate-id"),
                            ("0 @X@ INDI\n1 FAMC @GONE@", "unresolved-family-link")]:
            r = audit(SAMPLE.replace("0 TRLR", extra+"\n0 TRLR"))
            self.assertIn(code, [n["code"] for n in r["pending"]])
        r = audit(SAMPLE.replace("1 FAMS @F1@", "1 FAMS @ORPHAN@"))
        self.assertEqual([c["scope"] for c in r["conflicts"]], ["individual"])

    def test_competing_families(self):
        r = audit(SAMPLE.replace("1 FAMC @F1@", "1 FAMC @FX@\n2 PEDI BIRTH\n1 FAMC @F1@"))
        self.assertEqual(len(r["conflicts"]), 1)
        self.assertIn("competing-birth-families", [n["code"] for n in r["pending"]])

    def test_cycle_edges_quarantined(self):
        text = SAMPLE.replace("1 FAMS @F1@", "1 FAMS @F1@\n1 FAMC @F2@\n2 PEDI BIRTH").replace(
            "1 CHIL @I3@", "1 CHIL @I3@\n1 CHIL @I1@")
        report = audit(text)
        self.assertEqual(sum(n["code"] == "ancestry-cycle" for n in report["pending"]), 2)
        self.assertEqual([c["scope"] for c in report["conflicts"]], ["individual"])

    def test_malformed_level_is_fatal(self):
        with self.assertRaisesRegex(ValueError, "L2"):
            audit("0 @p@ INDI\n2 DATE 1900")


class Solver(unittest.TestCase):
    def test_exhaustive_assignments_oracle(self):
        # Compare the constraint solver with all 3^4 assignments on 250 small graphs.
        rng = random.Random(616)
        nodes = "ABCD"
        for case in range(250):
            edges = [Edge(a,b,"test",()) for a in nodes for b in nodes if a != b and rng.random() < .17]
            lows = {a:rng.randint(1, 3) for a in nodes if rng.random() < .7}
            highs = {a:rng.randint(1, 3) for a in nodes if rng.random() < .7}
            lo, prev = propagate(edges, lows)
            hi, nxt = propagate(edges, highs, backward=True)
            possible = []
            for values in product(range(1, 4), repeat=4):
                v = dict(zip(nodes, values))
                if all(lows.get(a,1) <= v[a] <= highs.get(a,3) for a in nodes) and all(
                        v[e.left] <= v[e.right] for e in edges):
                    possible.append(v)
            self.assertEqual(all(lo.get(a,1) <= hi.get(a,3) for a in nodes), bool(possible), case)
            for a in nodes:
                if possible:
                    self.assertEqual(lo.get(a,1), min(v[a] for v in possible))
                    self.assertEqual(hi.get(a,3), max(v[a] for v in possible))
                if a in lo:
                    source, path = trace(a, prev)
                    self.assertEqual(lo[a], lows[source])
                    self.assertEqual([source]+[e.right for e in path], [e.left for e in path]+[a])
                if a in hi:
                    end, path = trace(a, nxt)
                    self.assertEqual(hi[a], highs[end])
                    self.assertEqual([end]+[e.left for e in path], [e.right for e in path]+[a])


class Cli(unittest.TestCase):
    def run_cli(self, *args, data=None):
        return subprocess.run([sys.executable, "-B", str(ROOT/"chronicle.py"), *args],
                              input=data, capture_output=True, text=True)

    def test_exit_and_json(self):
        r = self.run_cli("-", "--json", "--fail-on-conflict", data="\ufeff"+SAMPLE)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(len(json.loads(r.stdout)["people"]), 6)
        self.assertEqual(self.run_cli(str(ROOT/"examples/same-day.ged"), "--fail-on-conflict").returncode, 0)
        error = self.run_cli("-", data="not a GEDCOM\n")
        self.assertEqual((error.returncode, error.stdout), (2, ""))
        self.assertIn("L1", error.stderr)
        self.assertEqual(self.run_cli("-", "--person", "@UNKNOWN@", data=SAMPLE).returncode, 2)


if __name__ == "__main__":
    unittest.main()
