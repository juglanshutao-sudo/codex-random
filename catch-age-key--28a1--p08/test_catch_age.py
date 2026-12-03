import csv
from fractions import Fraction
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
LENGTHS = "stratum,length_bin,total\n"
AGES = "stratum,length_bin,age,read_count\n"


def table(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class CatchAgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)

    def launch(self, length, age, name="result"):
        return subprocess.run([sys.executable, str(ROOT / "catch_age.py"), str(length),
                               str(age), str(self.work / name)], capture_output=True, text=True)

    def inputs(self, lengths, ages):
        lpath, apath = self.work / "l.csv", self.work / "a.csv"
        lpath.write_text(LENGTHS + lengths, encoding="utf-8")
        apath.write_text(AGES + ages, encoding="utf-8")
        return lpath, apath

    def test_spec_and_zero_versus_unaged(self):
        run = self.launch(ROOT/"examples/spec/lengths.csv", ROOT/"examples/spec/ages.csv")
        self.assertEqual(run.returncode, 0, run.stderr)
        out = self.work / "result"
        self.assertEqual([r["expected_exact"] for r in table(out/"ages.csv")], ["35","75"])
        self.assertEqual([r["status"] for r in table(out/"bins.csv")], ["covered","covered","unaged"])
        keys = table(out/"key.csv")
        self.assertEqual([(r["read_count"], r["read_total"], r["p_age_given_bin"]) for r in keys
                          if r["age"]=="2" and r["length_bin"]=="20"], [("0","2","0")])
        self.assertFalse(any(r["length_bin"]=="30" for r in keys))
        self.assertAlmostEqual(float(table(out/"ages.csv")[0]["prop_among_covered"]), 35/110)
        self.assertAlmostEqual(float(table(out/"ages.csv")[0]["assigned_share_of_total"]), 35/117)

    def test_independent_layers_and_row_permutation(self):
        sizes = ["北,10,7","南,10,10","北,20,2"]
        observations = ["北,10,1,1","北,10,2,2","南,10,2,3"]
        for name, lengths, ages in [("a", sizes, observations), ("b", sizes[::-1], observations[::-1])]:
            args = self.inputs("\n".join(lengths), "\n".join(ages))
            run = self.launch(*args, name)
            self.assertEqual(run.returncode, 0, run.stderr)
        for p in (self.work/"a").iterdir():
            self.assertEqual(p.read_bytes(), (self.work/"b"/p.name).read_bytes())
        by_layer = {(r["stratum"], r["age"]):r["expected_exact"] for r in table(self.work/"a/ages.csv")}
        self.assertEqual(by_layer, {("北","1"):"7/3", ("北","2"):"14/3", ("南","2"):"10"})
        balances = {r["stratum"]: (r["assigned"], r["unassigned"]) for r in table(self.work/"a/balance.csv")}
        self.assertEqual(balances, {"北": ("7","2"), "南": ("10","0")})

    def test_no_readings_and_empty_layer(self):
        result = self.launch(*self.inputs("all,10,9\nnone,20,0", ""))
        self.assertEqual(result.returncode, 0, result.stderr)
        out = self.work / "result"
        self.assertEqual(table(out/"ages.csv"), [])
        self.assertEqual([(r["stratum"], r["unassigned"], r["coverage"]) for r in table(out/"balance.csv")],
                         [("all","9","0"),("none","0","")])

    def test_zero_only_samples_leave_bin_unallocated(self):
        result = self.launch(*self.inputs("a,L,8", "a,L,0,0"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(table(self.work/"result/key.csv"), [])
        row = table(self.work/"result/ages.csv")[0]
        self.assertEqual((row["age"],row["prop_among_covered"],row["expected_exact"]),("0","","0"))
        self.assertEqual(table(self.work/"result/balance.csv")[0]["unassigned"],"8")

    def test_invalid_and_overwrite(self):
        for length, age in [("a,L,2", "a,L,0,3"),("a,L,2", "a,X,0,1"),
                            ("a,L,2\na,L,2", ""),("a,L,2","a,L,01,1\na,L,1,1"),
                            ("a,L,-1",""),("a,L,2","a,L,1,1.5"),("a,,2",""),("","")]:
            with self.subTest(length=length, age=age):
                run = self.launch(*self.inputs(length, age))
                self.assertEqual(run.returncode, 2)
                self.assertFalse((self.work/"result").exists())
        args = self.inputs("a,L,2", "")
        self.assertEqual(self.launch(*args).returncode, 0)
        self.assertEqual(self.launch(*args).returncode, 2)
        self.assertEqual(table(self.work/"result/balance.csv")[0]["total"], "2")

    def test_parse_error_locates_file_and_physical_lines(self):
        for name in ["a.csv","l.csv"]:
            with self.subTest(name=name):
                lengths, ages = self.inputs("a,L,3\n", "a,L,0,1\n")
                path = self.work / name
                with path.open("a") as handle:
                    handle.write('"unterminated\ncontinued')
                result = self.launch(lengths, ages)
                self.assertEqual(result.returncode, 2)
                self.assertIn(f"{path} 第 3–4 行", result.stderr)
                self.assertFalse((self.work / "result").exists())
        for path in self.inputs("a,L,3\n", "a,L,0,1\n"):
            self.assertTrue(path.exists())
        self.assertEqual(self.launch(lengths, ages).returncode, 0)

    def test_prepare_rerun_diagnostics_and_recovery(self):
        out = self.work / "prepared"
        cmd = [sys.executable, str(ROOT / "prepare_spot.py")]
        self.assertEqual(subprocess.run(cmd+[str(out)], capture_output=True).returncode, 0)
        original = {p.name:p.read_bytes() for p in out.iterdir()}
        for dest in [out, out/"ages.csv"/"child"]:
            result = subprocess.run(cmd+[str(dest)], text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn(str(out),result.stderr)
        self.assertEqual(original,{p.name:p.read_bytes() for p in out.iterdir()})
        self.assertEqual(subprocess.run(cmd+[str(self.work/"new")], capture_output=True).returncode, 0)

    def test_publish_preserves_directory_reserved_during_staging(self):
        from catch_age import publish
        for contents in [[], ["existing.txt"]]:
            with self.subTest(contents=contents), tempfile.TemporaryDirectory() as tmp:
                parent = Path(tmp)
                out = parent / "result"
                original = {}

                def sample_rows():
                    # Materialize an already-claimed destination before publication.
                    out.mkdir()
                    original["inode"] = out.stat().st_ino
                    for name in contents:
                        (out/name).write_bytes(b"existing")
                    yield ["fish"]

                with self.assertRaises((OSError,ValueError)):
                    publish({"sample.csv": (["kind"],sample_rows())},out)
                self.assertEqual(out.stat().st_ino, original["inode"])
                self.assertEqual(sorted(p.name for p in out.iterdir()), contents)
                for name in contents:
                    self.assertEqual((out/name).read_bytes(), b"existing")
                self.assertEqual(list(parent.iterdir()), [out])

    def test_publish_cleans_unfinished_stage(self):
        from catch_age import publish
        def interrupted_rows():
            yield ["fish"]
            raise OSError("interrupted write")

        with self.assertRaisesRegex(OSError,"interrupted write"):
            publish({"sample.csv": (["kind"],interrupted_rows())}, self.work/"result")
        self.assertEqual(list(self.work.iterdir()),[])

    def test_full_age_audit_and_missing_class(self):
        out = self.work/"audit"
        result = subprocess.run([sys.executable, str(ROOT/"audit_spot.py"),str(out)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        rows = table(out/"age_errors.csv")
        self.assertEqual([int(r["reference_count"]) for r in rows],[25,248,58,56,15,1])
        self.assertEqual([int(r["retained_count"]) for r in rows],[3,38,10,18,3,0])
        self.assertEqual(rows[-1]["in_estimated_ages"],"0")
        self.assertEqual(rows[-1]["estimated_count"],"")
        self.assertEqual(Fraction(rows[-1]["estimated_minus_reference"]),-1)
        self.assertEqual(sum(Fraction(r["estimated_minus_reference"]) for r in rows),0)
        self.assertEqual(table(out/"summary.csv")[0]["total_variation_exact"],"239/4030")
        missing = table(out/"missed_age_lengths.csv")
        self.assertEqual([(r["age"],r["teaching_length_in"],r["reference_count"]) for r in missing],
                         [("5","12.4","1")])
        from audit_spot import comparable
        for full, retained in [([(7,None)],[(7,1)]), ([(7,1)],[(8,None)]),
                               ([(7,1),(7,2)],[(7,1),(7,1)])]:
            with self.assertRaises(ValueError):
                comparable(full,retained)

    def test_spot_from_original_with_sql_oracle(self):
        raw = table(ROOT/"raw/SpotVA2.csv")
        self.assertEqual(len(raw),403)
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE fish (tl REAL, age INTEGER)")
        db.executemany("INSERT INTO fish VALUES (?,?)",
                       [(r["tl"], None if r["age"]=="NA" else int(r["age"])) for r in raw])
        sql = """WITH cells AS (SELECT CAST(tl AS INT) AS b, age, COUNT(*) AS n
                       FROM fish GROUP BY b,age),
                 totals AS (SELECT b, SUM(n) AS total,
                            SUM(CASE WHEN age IS NULL THEN 0 ELSE n END) AS aged
                            FROM cells GROUP BY b)
                 SELECT age, SUM(1.0*c.n*t.total/t.aged)
                 FROM cells c JOIN totals t ON c.b=t.b WHERE age IS NOT NULL GROUP BY age"""
        expected = dict(db.execute(sql))
        tmp_inputs = self.work/"input"
        subprocess.run([sys.executable, str(ROOT/"prepare_spot.py"), str(tmp_inputs)], check=True,
                       capture_output=True)
        for name in ["ages.csv","lengths.csv"]:
            self.assertEqual((tmp_inputs/name).read_bytes(), (ROOT/"examples/spot"/name).read_bytes())
        result = self.launch(tmp_inputs/"lengths.csv", tmp_inputs/"ages.csv")
        self.assertEqual(result.returncode, 0, result.stderr)
        ages = {int(r["age"]):Fraction(r["expected_exact"]) for r in table(self.work/"result/ages.csv")}
        self.assertEqual(set(ages),set(expected))
        for age,n in expected.items():
            self.assertAlmostEqual(float(ages[age]), n)
        self.assertEqual(sum(ages.values()),403)
        self.assertEqual(db.execute("SELECT COUNT(age) FROM fish").fetchone()[0],72)


if __name__ == "__main__":
    unittest.main()
