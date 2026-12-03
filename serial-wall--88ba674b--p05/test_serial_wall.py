import csv
from datetime import date, timedelta
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from serial_wall import Row, coverage, identities, issn, read_file, reconcile, segments
from wall import wall_bounds

HERE = Path(__file__).resolve().parent
TODAY = date(2024, 3, 15)
START = date(2024, 1, 1).toordinal()
WINDOW = (START, TODAY.toordinal())
META = {s: {"filename": f"{s}.tsv"} for s in ("old", "new")}


def row(side="old", line=2, **values):
    return Row(side, line, {"publication_title": "A", "title_id": "a", "date_first_issue_online": "2010-01-01",
                           "coverage_depth": "fulltext", "online_identifier": "2049-3630", **values})


def table(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def cli(old, new, out, *extra):
    return subprocess.run([sys.executable, str(HERE/"serial_wall.py"), str(old), str(new),
                           "--identity", "same-package", "--as-of", str(TODAY), "--start", "2023-12-01",
                           "--end", str(TODAY), "--out", str(out), *extra], text=True, capture_output=True)


class TestMechanisms(unittest.TestCase):
    def test_granularity_and_leap(self):
        for day in (date(2024, 2, 28), date(2024, 2, 29), date(2024, 3, 1), date(2025, 1, 1)):
            for n in (1, 2, 12, 30, 365):
                for unit in "DMY":
                    # Walk backward from the cutoff, counting whole calendar buckets.
                    curr = day
                    groups = 1
                    def label(d):
                        return {"D": d, "M": (d.year, d.month), "Y": d.year}[unit]
                    while True:
                        previous = curr - timedelta(days=1)
                        if label(previous) != label(curr):
                            groups += 1
                            if groups > n:
                                break
                        curr = previous
                    self.assertEqual(wall_bounds(f"R{n}{unit}", day)[0], curr.toordinal())
                    self.assertEqual(wall_bounds(f"P{n}{unit}", day)[1], previous.toordinal())
        self.assertEqual(wall_bounds("R10Y;P30D", TODAY), (date(2015,1,1).toordinal(), date(2024,2,14).toordinal()))
        for rule in ("R1Y;R1Y", "P0D", "P1W", "R2Y;"):
            with self.assertRaises(ValueError):
                wall_bounds(rule, TODAY)

    def test_daily_set_oracle(self):
        rng = random.Random(811)
        for _ in range(150):
            entries = []
            for side in ("old", "new"):
                for i in range(1, 1 + rng.randrange(7)):
                    a, b = sorted(rng.sample(range(START, START+60), 2))
                    l, h = rng.randint(a,b), rng.randint(a,b)
                    entries.append((row(side, i), (a,b), (l,h)))
            truth = {}
            for day in range(START, START + 60):
                states = {}
                for side in ("old", "new"):
                    pos = [r.line for r, p, d in entries if r.side == side and p[0] <= day <= p[1]]
                    det = [r.line for r, p, d in entries if r.side == side and d[0] <= day <= d[1]]
                    states[side] = {1} if det else ({0, 1} if pos else {0})
                outcomes = {(a,b) for a in states["old"] for b in states["new"]}
                if outcomes != {(0,0)}:
                    known = {frozenset({(1,0)}):"lost", frozenset({(0,1)}):"gained",
                             frozenset({(1,1)}):"unchanged"}
                    truth[day] = known.get(frozenset(outcomes), "uncertain")
            actual = {}
            for status, lo, hi, *refs in segments(entries):
                for day in range(date.fromisoformat(lo).toordinal(), date.fromisoformat(hi).toordinal()+1):
                    self.assertNotIn(day, actual)
                    actual[day] = status
            self.assertEqual(truth, actual)

    def test_partial_and_invalid(self):
        for field, value in (("date_first_issue_online","2024-02-31"),("embargo_info","P1W"),
                             ("coverage_depth",""),("publication_type","periodical"),("notes","No issue 7"),("num_last_vol_online","20")):
            p, d, notes = coverage(row(**{field:value}), TODAY, WINDOW)
            self.assertLessEqual(*p)
            self.assertGreater(*d)
            self.assertTrue(notes)
        p,d,_ = coverage(row(date_first_issue_online="2024-02"), TODAY, WINDOW)
        self.assertEqual(date.fromordinal(p[0]), date(2024,2,1))
        self.assertEqual(date.fromordinal(d[0]), date(2024,2,29))

    def test_electronic_identity_changes_despite_shared_print_id(self):
        shared = {"print_identifier":"2049-3630"}
        before = row("old", online_identifier="1476-4687", **shared)
        after = row("new", online_identifier="2434-561X", **shared)
        changes, review, _ = reconcile([before, after], META, "same-package", TODAY, WINDOW)
        self.assertEqual({r[4] for r in changes}, {"uncertain"})
        self.assertEqual({r[1] for r in review if "changed online_identifier" in r[3]}, {before.ref, after.ref})
        partial = row("new", online_identifier="", **shared)
        self.assertFalse(list(identities([before, partial], "same-package"))[0][2])

    def test_identity(self):
        self.assertEqual(issn("2434561x"), "2434-561X")
        self.assertIsNone(issn("2049-3631"))
        fixtures = [
            [row(), row("new", title_id="b"), row("new", 3, title_id="c")],
            [row(), row("new", online_identifier="1476-4687")],
            [row(), row("old",3, publication_title="Different", online_identifier="1476-4687")],
            [row(), row("new", title_id="", online_identifier="", publication_title="A")],
        ]
        for case in fixtures:
            comp = list(identities(case, "same-package"))
            self.assertEqual(len(comp),1)
            self.assertTrue(comp[0][2])
            changes, review, _ = reconcile(case, META, "same-package", TODAY, WINDOW)
            self.assertEqual({c[4] for c in changes}, {"uncertain"})
            self.assertTrue(review)
        comp = list(identities([row(), row("new",title_id="renamed", publication_title="B")], "issn"))
        self.assertEqual((len(comp),comp[0][2]), (1,[]))
        old = row(online_identifier="", publication_title="old")
        new = row("new", online_identifier="", publication_title="new")
        self.assertEqual(len(list(identities([old,new],"issn"))), 2)
        self.assertEqual(len(list(identities([old,new],"same-package"))), 1)

    def test_depth_and_unknown(self):
        for other, statuses in (("abstracts", {"lost","gained"}), ("unlisted", {"uncertain"})):
            changes, _, _ = reconcile([row(), row("new",coverage_depth=other)], META,"same-package",TODAY,WINDOW)
            self.assertEqual({c[4] for c in changes},statuses)

    def test_identical_and_shuffle(self):
        path = HERE/"samples"/"scenario-new.tsv"
        old, _ = read_file(path, "old")
        new, _ = read_file(path, "new")
        def project(rows):
            return sorted(c[:7] for c in reconcile(rows, META, "same-package", TODAY, WINDOW)[0])
        baseline = project(old + new)
        self.assertLessEqual({c[4] for c in baseline}, {"unchanged","uncertain"})
        random.Random(123).shuffle(old)
        new.reverse()
        self.assertEqual(project(old+new), baseline)


class TestWorkflow(unittest.TestCase):
    def test_reopen_demo_and_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)/"report"
            old, new = [HERE/"samples"/f"scenario-{s}.tsv" for s in ("old","new")]
            result = cli(old, new, out)
            self.assertEqual(result.returncode, 0, result.stderr)
            for dest in sorted(out.iterdir()):
                self.assertEqual(dest.read_bytes(), (HERE/"samples"/"scenario-report"/dest.name).read_bytes())
            intervals = table(out/"intervals.tsv")
            observed = {(x["status"], x["first"], x["last"]) for x in intervals
                        if x["key"] == "id:delta" and x["coverage_depth"] == "fulltext"}
            self.assertIn(("lost","2024-01-16","2024-01-31"), observed)
            self.assertIn(("gained","2024-02-29","2024-02-29"), observed)
            sources = {s["source_row"]:json.loads(s["fields_json"]) for s in table(out/"sources.tsv")}
            for entry in intervals:
                for col in ("old_possible","new_possible","old_definite","new_definite"):
                    for num in filter(None,entry[col].split(",")):
                        self.assertIn(f"{col.split('_')[0]}:{num}", sources)

    def test_reordered_physical_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            files = []
            for side in ("old","new"):
                source = HERE/"samples"/f"scenario-{side}.tsv"
                header, *records = source.read_bytes().splitlines()
                dest = base/source.name
                dest.write_bytes(b"\n".join([header, *reversed(records)]) + b"\n")
                files.append(dest)
            out = base/"result"
            self.assertEqual(cli(*files,out).returncode,0)
            def normalized(folder):
                rows = {x["source_row"]: x["fields_json"] for x in table(folder/"sources.tsv")}
                expanded = []
                for entry in table(folder/"intervals.tsv"):
                    fixed = tuple(entry[k] for k in ("key","coverage_depth","status","first","last"))
                    evidence = []
                    for k in ("old_possible","new_possible","old_definite","new_definite"):
                        side = k.split("_")[0]
                        evidence.append(tuple(sorted(rows[f"{side}:{n}"] for n in entry[k].split(",") if n)))
                    expanded.append((fixed, evidence))
                return sorted(expanded)
            self.assertEqual(normalized(out), normalized(HERE/"samples"/"scenario-report"))

    def test_bad_file_windows_and_existing_output(self):
        old = HERE/"samples"/"scenario-old.tsv"
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            out = base/"report"
            bad = base/"bad.tsv"
            for data in (b"x\ty\n", old.read_bytes()+b"too\tfew\n", b"\xff"):
                bad.write_bytes(data)
                cmd = cli(old,bad,out)
                self.assertEqual(cmd.returncode, 2)
                self.assertIn("bad.tsv", cmd.stderr)
                self.assertFalse(out.exists())
            cmd = cli(old, old, out, "--end","2024-03-16")
            self.assertEqual(cmd.returncode,2)
            self.assertFalse(out.exists())
            out.mkdir()
            (out/"keep").write_text("original")
            self.assertEqual(cli(old, old, out).returncode,2)
            self.assertEqual((out/"keep").read_text(),"original")

    def test_public_fixture(self):
        ctx = HERE/"samples"
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)/"run"
            p = cli(ctx/"public-bundle.tsv",ctx/"public-all.tsv",out,"--identity","issn",
                    "--as-of","2026-12-02","--start","2021-01-01","--end","2026-12-02")
            self.assertEqual(p.returncode,0,p.stderr)
            for path in out.iterdir():
                self.assertEqual(path.read_bytes(),(ctx/"public-report"/path.name).read_bytes())
            self.assertEqual(json.loads((out/"run.json").read_text())["inputs"]["new"]["rows"],9)


if __name__ == "__main__":
    unittest.main()
