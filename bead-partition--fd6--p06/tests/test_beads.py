import hashlib
import json
import random
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from beadcore import Group, Index, Invalid, Runs, audit, expression, gro_count, load_index

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/beads.ndx"
GRO = ROOT / "examples/beads.gro"


class CliTests(unittest.TestCase):
    def invoke(self, command, *args, src=EXAMPLE, code=0):
        cmd = [sys.executable, str(ROOT / "beads.py"), command, str(src), *map(str, args)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(proc.returncode, code, proc.stderr or proc.stdout)
        return json.loads(proc.stdout) if proc.stdout else proc.stderr

    def test_partition_policy_and_witnesses(self):
        args = ["--total", 8, "--gro", GRO, "--group", "A", "--group", "B"]
        audit1 = self.invoke("audit", *args)
        self.assertEqual(audit1["gap_sample"], [3, 6, 7])
        self.assertEqual(audit1["overlap_sample"][0]["id"], 2)
        self.assertEqual([m["lines"] for m in audit1["overlap_sample"][0]["memberships"]], [[4, 4], [6]])
        self.assertEqual(self.invoke("audit", *args, "--require-partition", code=1), audit1)
        self.assertIn("more than once", self.invoke("audit", *args, "--group", "#0", code=2))

    def test_exact_and_empty_partition(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "groups.ndx"
            src.write_text("[ even ]\n2 4\n[ odd ]\n1 3\n[ none ]\n")
            args = ["--total", 4, "--group", "even", "--group", "odd", "--group", "none"]
            result = self.invoke("audit", *args, "--require-partition", src=src)
            self.assertEqual(result["multiplicity_histogram"], {"1": 4})
            self.assertTrue(result["exact_partition"])

    def test_export_roundtrip_and_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "new.ndx"
            src = Path(tmp) / "original.ndx"
            original = EXAMPLE.read_bytes()
            src.write_bytes(original)
            args = ["--gro", GRO, "--expr", "~(A | B)", "--name", "Free beads", "--trace", 3, "--trace", 2]
            d = self.invoke("derive", *args, "--out", out, src=src)
            self.assertEqual(out.read_text(), "[ Free beads ]\n3 6 7\n")
            self.assertEqual(d["export"]["sha256"], hashlib.sha256(out.read_bytes()).hexdigest())
            self.assertEqual(d["trace"][0]["selected"], True)
            self.assertEqual(d["trace"][1]["inputs"][0]["lines"], [4, 4])
            self.assertEqual(load_index(out, 8).groups[0].lines.keys(), {3, 6, 7})
            self.assertIn("exists", self.invoke("derive", *args, "--out", src, src=src, code=2))
            self.assertIn("exists", self.invoke("derive", *args, "--out", out, src=src, code=2))
            self.assertEqual(src.read_bytes(), original)
            self.assertEqual(sorted(x.name for x in Path(tmp).iterdir()), ["new.ndx", "original.ndx"])

    def test_duplicate_and_name_order(self):
        inspected = self.invoke("inspect", "--total", 8)
        self.assertEqual(inspected["groups"][0]["entries"], 4)
        self.assertEqual(inspected["groups"][0]["unique"], 3)
        self.assertEqual(inspected["groups"][0]["duplicate_sample"], [{"id": 2, "lines": [4, 4]}])
        r = self.invoke("derive", "--total", 8, "--expr", '"0" | "edge / fine"')
        self.assertEqual(r["range_sample_inclusive"], [[6, 8]])
        self.assertEqual(self.invoke("derive", "--total", 8, "--expr", "Empty")["members"], 0)

    def test_out_of_domain_or_missing(self):
        self.assertIn("declare", self.invoke("inspect", code=2))
        self.assertIn("disagrees", self.invoke("inspect", "--total", 7, "--gro", GRO, code=2))
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "bad.ndx"
            for n in (0, 9):
                src.write_text(f"[ Z ]\n1\n{n}\n")
                self.assertIn(f":3: bead {n}", self.invoke("inspect", "--total", 8, src=src, code=2))

    def test_native_verification_failure_prevents_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tool, dst = root / "reader", root / "result.ndx"
            args = ["--total", 8, "--expr", "A", "--verify-with-gmx", tool]
            self.assertIn("requires --out", self.invoke("derive", *args, code=2))
            self.assertIn("not found", self.invoke("derive", *args, "--out", dst, code=2))
            for replay, diagnostic in [("[ Other ]\n1 2 5\n", "changed group name"),
                                       ("[ Derived ]\n2 1 5\n", "changed membership"),
                                       ("[ Derived ]\n1 2\n", "ended after"),
                                       ("[ Derived ]\n1 2 5 5\n", "changed membership")]:
                # Inject a second-reader disagreement; actual GROMACS is covered
                # separately in evidence/native_probe.py.
                tool.write_text("#!/usr/bin/env python3\nfrom pathlib import Path\n"
                                f"Path('roundtrip.ndx').write_text({replay!r})\n")
                tool.chmod(0o700)
                self.assertIn(diagnostic, self.invoke("derive", *args, "--out", dst, code=2))
                self.assertEqual(list(root.iterdir()), [tool])

    def test_sparse_universe_and_export_guard(self):
        n = 2_147_483_647
        args = ["--total", n, "--expr", "~A", "--limit", 2]
        result = self.invoke("derive", *args)
        self.assertEqual(result["members"], n - 3)
        self.assertEqual(result["range_sample_inclusive"], [[3, 4], [6, n]])
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "too-large.ndx"
            self.assertIn("exceed", self.invoke("derive", *args, "--out", dst, code=2))
            self.assertFalse(dst.exists())
        audit1 = self.invoke("audit", "--total", n, "--group", "A", "--limit", 0)
        self.assertEqual(audit1["gaps"], n - 3)
        self.assertEqual(audit1["gap_sample"], [])


class CoreTests(unittest.TestCase):
    def test_expression_matrix(self):
        idx = load_index(EXAMPLE, 8)
        cases = {"A|B&Empty": [1, 2, 5], "(A|B)&Empty": [], "~A&B": [4, 8],
                 "A-B&B": [], "~~#0": [1, 2, 5], "A^B": [1, 4, 5, 8]}
        for expr, expected in cases.items():
            with self.subTest(expr=expr):
                self.assertEqual(list(expression(expr, idx)[0].ids()), expected)
        for bad in ("", "A|", "A B", "()", "(A", "A)", "A~B", "A||B", '"x', "Missing", "#99"):
            with self.subTest(expr=bad), self.assertRaises(ValueError):
                expression(bad, idx)

    def test_duplicate_names_and_bad_headers(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "test.ndx"
            src.write_text("[ S ]\n3\n[ S ]\n4")
            idx = load_index(src, 8)
            with self.assertRaisesRegex(Invalid, "ambiguous"):
                expression("S", idx)
            self.assertEqual(list(expression("#1", idx)[0].ids()), [4])
            for data in ("", "1 2", "[ ]", "[ X ] extra", "[ X ]\n3.5", "[ X ]\n-3"):
                src.write_text(data)
                with self.subTest(data=data), self.assertRaises(Invalid):
                    load_index(src, 8)

    def test_gro_complete_frame(self):
        data = GRO.read_text().splitlines()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "frame.gro"
            for rows in (data[:-1], data[:-3] + data[-1:], data + data, data[:-1] + ["NaN 1 1"],
                         data[:2] + ["junk"] + data[3:]):
                path.write_text("\n".join(rows))
                with self.assertRaises(Invalid):
                    gro_count(path)
            record = data[2][:15] + "    0" + "".join(f"{x:10.5f}" for x in (-12.345, -23.456, 0.2))
            velocities = "".join(f"{v:10.6f}" for v in (0.01, -0.02, 0.03))
            path.write_text("\n".join(["extended-precision frame", "1", record + velocities, "1 1 1"]))
            self.assertEqual(gro_count(path), 1)

    def test_gro_numeric_syntax_and_record_lines(self):
        rows = GRO.read_text().splitlines()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "numbers.gro"
            malformed = [(1, value, 2) for value in ("1_0", "８", "8.0", "0", "2147483648")]
            malformed.extend((2, value + rows[2][5:], 3) for value in ("  1_2", "    １", "  + 1"))
            malformed.extend((2, rows[2][:15] + value + rows[2][20:], 3)
                             for value in ("  1_2", "    ２", "     "))
            malformed.extend((-1, value + " 1 1", 11)
                             for value in ("1_0.0", "NaN", "Inf", "1e999", "１.０", "1e", "0x1"))
            for field, text, line_number in malformed:
                case = rows.copy()
                case[field] = text
                path.write_text("\n".join(case))
                with self.subTest(field=field, text=text), self.assertRaisesRegex(Invalid, f":{line_number}:"):
                    gro_count(path)
            rows[1] = "+0000000000008"
            for i, serial in enumerate(("99998", "99999", "    0", "    1", "    1", "   +2", "   -1", "    3"), 2):
                rows[i] = "   -2" + rows[i][5:15] + serial + rows[i][20:]
            for box in ("+1. .5 -0.5E+1", "1 1 1 0 0 -2e-3 0 0 0"):
                rows[-1] = box
                path.write_text("\n".join(rows))
                self.assertEqual(gro_count(path), 8)

    def test_seeded_algebra_and_coverage(self):
        rng = random.Random(476)
        for _ in range(600):
            n = rng.randint(1, 45)
            whole = set(range(1, n + 1))
            sets = [{k for k in whole if rng.random() < .35} for _ in range(3)]
            groups = []
            for i, s in enumerate(sets):
                groups.append(Group("ABC"[i], i, 1, {k: [1] for k in s}, Runs.from_ids(s)))
            idx = Index(groups, n, "")
            a, b, c = sets
            expected = (whole - (a | b)) ^ (b - (a & c))
            self.assertEqual(set(expression("~(A|B) ^ (B - (A&C))", idx)[0].ids()), expected)
            found = audit(groups, n, 5)
            bins = Counter(sum(id_ in s for s in sets) for id_ in whole)
            self.assertEqual(found["multiplicity_histogram"], {str(k): v for k, v in bins.items()})
            self.assertEqual(found["gap_sample"], sorted(whole.difference(*sets))[:5])
            self.assertEqual([e["id"] for e in found["overlap_sample"]],
                             sorted(k for k in whole if sum(k in s for s in sets) > 1)[:5])


if __name__ == "__main__":
    unittest.main()
