import contextlib
from collections import defaultdict
import hashlib
import io
import json
from pathlib import Path
import random
import unittest

from ancestor_slots import CycleError, audit, main, numbered_route
from ged_reader import DataError, Link, Pedigree, read


BASE = Path(__file__).resolve().parent
RIVER = BASE / "fixtures/river.ged"
RAW = RIVER.read_bytes()


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(map(str, args)))
    return code, out.getvalue(), err.getvalue()


def small(text):
    return read(("0 HEAD\n1 GEDC\n2 VERS 7.0\n" + text + "\n0 TRLR\n").encode())


class AuditTests(unittest.TestCase):
    def test_golden_table_and_chains_against_source(self):
        code, raw, err = run("report", RIVER, "R", "--json")
        self.assertEqual((code, err), (0, ""))
        doc = json.loads(raw)
        self.assertEqual(doc["source_sha256"], hashlib.sha256(RAW).hexdigest())
        self.assertEqual([(r["known_slots"], r["unique_people"]) for r in doc["generations"]],
                         [(2, 2), (4, 3), (1, 1), (0, 0)])
        self.assertEqual([(r["id"], r["slots"]) for r in doc["duplicates"]], [("@C@", 2), ("@E@", 2)])
        text = RAW.decode().splitlines()
        for person in doc["duplicates"]:
            self.assertEqual(len(person["paths"]), 2)
            self.assertNotEqual(*person["paths"])
            for path in person["paths"]:
                cursor = "@R@"
                for step in path:
                    self.assertEqual(step["child"], cursor)
                    cursor = step["parent"]
                    self.assertEqual(text[step["famc_line"]-1], "1 FAMC " + step["family"])
                    self.assertEqual(text[step["role_line"]-1], "1 " + step["role"] + " " + cursor)
                self.assertEqual(cursor, person["id"])
        self.assertEqual([len(p) for p in doc["duplicates"][1]["paths"]], [2, 3])

    def test_filtering_and_event_role(self):
        tree = read(RAW)
        for policy, expected in [("all", [3, 4, 1]), ("birth", [2, 2, 1])]:
            doc = audit(tree, "@R@", 3, policy)
            self.assertEqual([r["known_slots"] for r in doc["generations"]], expected)
        links = audit(tree, "@R@", 1, "all")["family_links"]
        self.assertEqual(links[1]["included_roles"], ["WIFE"])
        self.assertEqual(links[1]["adoption_roles"], ("WIFE",))

    def test_cycle_reports_chain_and_no_totals(self):
        code, out, err = run("report", BASE / "fixtures/loop.ged", "A")
        self.assertEqual((code, out), (3, ""))
        self.assertIn("@F1@.HUSB[L6/L13]", err)
        self.assertIn("@F2@.HUSB[L10/L16]", err)

    def test_depth_limits_root_list_and_read_errors(self):
        self.assertIn("@R@\t小舟 /林/", run("list", RIVER)[1])
        self.assertEqual(json.loads(run("report", RIVER, "@A@", "--depth", 0, "--json")[1])["generations"], [])
        for args in [("report", RIVER, "MISSING"), ("report", RIVER, "R", "--depth", 129),
                     ("list", BASE / "absent.ged")]:
            self.assertEqual(run(*args)[0:2], (2, ""))

    def test_complete_parent_sets_and_disputed_exclusions(self):
        text = """0 @R@ INDI
1 FAMC @F1@
2 PEDI BIRTH
1 FAMC @F2@
2 PEDI OTHER
3 PHRASE Household register
1 FAMC @F3@
2 STAT CHALLENGED
1 FAMC @F4@
2 STAT DISPROVEN
0 @A@ INDI
0 @B@ INDI
0 @F1@ FAM
1 WIFE @A@
1 CHIL @R@
0 @F2@ FAM
1 WIFE @A@
1 HUSB @B@
1 CHIL @R@
0 @F3@ FAM
1 HUSB @R@
0 @F4@ FAM
1 WIFE @R@"""
        doc = audit(small(text), "@R@", 1, "all")
        self.assertEqual(doc["generations"][0]["known_slots"], 3)
        self.assertEqual(len(doc["duplicates"][0]["paths"]), 2)
        self.assertEqual(doc["family_links"][1]["phrase"], "Household register")
        self.assertTrue(all(link["excluded_reason"] for link in doc["family_links"][2:]))

    def test_void_missing_reciprocal_and_nested_events(self):
        tree = small("""0 @R@ INDI
1 BIRT
2 FAMC @F@
1 FAMC @VOID@
0 @F@ FAM
1 WIFE @VOID@
1 CHIL @R@""")
        doc = audit(tree, "@R@", 2, "all")
        self.assertEqual([r["known_slots"] for r in doc["generations"]], [0, 0])
        self.assertEqual(len(doc["family_links"]), 2)
        self.assertIn("CHIL", doc["family_links"][1]["excluded_reason"])

    def test_bad_syntax_types_dangling_and_ambiguous(self):
        for inp in [b'\xff', RAW.replace(b'7.0', b'5.5.1'), RAW.replace(b'0 TRLR', b'1 TRLR'),
                    RAW.replace(b'1 FAMC @FR@', b'3 FAMC @FR@'), RAW.replace(b'0 @C@ INDI', b'0 @B@ INDI'),
                    RAW.replace(b'1 HUSB @E@', b'1 HUSB @XX@'), RAW.replace(b'1 FAMC @FS@', b'1 FAMC @FR@'),
                    RAW.replace(b'1 WIFE @T@', b'1 WIFE @S@'), RAW.replace(b'2 PEDI BIRTH', b'2 PEDI BIHR')]:
            with self.subTest(inp=inp[:40]), self.assertRaises(DataError):
                read(inp)

    def test_adoption_event_target_and_parent_reciprocals(self):
        altered = RAW.replace(b"2 FAMC @FS@", b"2 FAMC @ABSENT@")
        with self.assertRaisesRegex(DataError, "行 13 .*ADOP.FAMC.*@ABSENT@"):
            read(altered)
        with self.assertRaisesRegex(DataError, "FAMS.*@ABSENT@"):
            read(RAW.replace(b"1 FAMS @FR@", b"1 FAMS @ABSENT@", 1))
        tree = read(RAW.replace(b"1 FAMS @FR@", b"1 NOTE absent", 1))
        report = audit(tree, "@R@", 1, "all")
        self.assertEqual(report["generations"][0]["known_slots"], 3)
        self.assertEqual(report["family_links"][0]["notes"], ["HUSB L44 → @A@ 缺少 INDI.FAMS @FR@ 反向记录"])

    def test_bom_crlf_extended_records_anonymous_name_escape(self):
        tree = read(b'\xef\xbb\xbf' + RAW.replace(b'0 TRLR', b'0 INDI\n1 NAME @@M\n0 @X@ _X\n1 FAMC xyz\n0 TRLR').replace(b'\n', b'\r\n'))
        self.assertEqual(tree.names["line-62"], "@M")

    def test_deep_compression_and_separate_cycle(self):
        names, links, parents, children = {}, defaultdict(list), {}, {}
        for level in range(61):
            for suffix in ("A", "B"):
                key = f"{level}{suffix}"
                names[key] = key
                if level < 60:
                    fam = f"family-{key}"
                    links[key].append(Link(fam, level, "BIRTH", "PROVEN", "", ()))
                    parents[fam] = [(role, f"{level + 1}{parent}", level) for role, parent in
                                    (("HUSB", "A"), ("WIFE", "B"))]
                    children[fam] = {key}
        tree = Pedigree(names, links, parents, children, {}, "7.0")
        doc = audit(tree, "0A", 60, "birth")
        self.assertEqual(doc["generations"][-1]["known_slots"], 2**60)
        self.assertEqual(doc["duplicates"][0]["slots"], 2**59)
        tree.parents["family-0B"][0] = ("HUSB", "0B", 0)
        self.assertEqual(audit(tree, "0A", 2, "all")["generations"][-1]["known_slots"], 4)
        with self.assertRaises(CycleError):
            audit(tree, "0B", 2, "birth")

    def test_numbered_route_cli_and_bad_ordinals(self):
        file = BASE / "fixtures/braided.ged"
        args = ("trace", file, "R", "A4", "--generation", 4)
        code, out, err = run(*args, "--ordinal", 7, "--json")
        self.assertEqual((code, err), (0, ""))
        doc = json.loads(out)
        self.assertEqual(doc["total"], 8)
        self.assertEqual([s["parent"] for s in doc["path"]], ["@B1@", "@B2@", "@A3@", "@A4@"])
        for index in (0, 9):
            self.assertEqual(run(*args, "--ordinal", index)[0:2], (2, ""))
        self.assertEqual(run("trace", file, "R", "R", "--generation", 0, "--ordinal", 1)[0], 0)
        self.assertEqual(run("trace", file, "R", "A4", "--generation", 3, "--ordinal", 1)[0], 2)

    def test_distinct_families_share_person_and_verify_warnings(self):
        tree = small("""0 @R@ INDI
1 FAMC @ONE@
1 FAMC @TWO@
0 @A@ INDI
0 @ONE@ FAM
1 HUSB @A@
0 @TWO@ FAM
1 WIFE @A@""")
        for index, family in [(1, "@ONE@"), (2, "@TWO@")]:
            route = numbered_route(tree, "@R@", "@A@", 1, index, "all")
            self.assertEqual((route["total"], route["path"][0]["family"]), (2, family))
            self.assertIn("FAMS", route["family_links"][0]["notes"][-1])

    def test_enumerated_oracle_on_24_fixed_dags(self):
        for seed in range(24):
            rng = random.Random(seed)
            n = 9
            names = {str(x): str(x) for x in range(n)}
            links, parents, children, adjacency = defaultdict(list), {}, {}, {}
            for i in range(n):
                child = str(i)
                choices = list(range(i + 1, n))
                dests = [str(x) for x in rng.sample(choices, min(len(choices), rng.randrange(3)))]
                adjacency[child] = dests
                fam = "F" + child
                links[child].append(Link(fam, i, "BIRTH", "PROVEN", "", ()))
                parents[fam] = list(zip(["HUSB", "WIFE"], dests, [i, i]))
                children[fam] = {child}
            doc = audit(Pedigree(names, links, parents, children, {}, "7.0"), "0", 5, "birth")
            expected = defaultdict(list)
            def enumerate_paths(path):
                if len(path) == 6:
                    return
                for dest in adjacency[path[-1]]:
                    extended = (*path, dest)
                    expected[dest].append(extended)
                    enumerate_paths(extended)
            enumerate_paths(("0",))
            self.assertEqual({p["id"]: p["slots"] for p in doc["duplicates"]},
                             {k: len(v) for k, v in expected.items() if len(v) > 1})
            for endpoint, routes in expected.items():
                for generation in sorted({len(route)-1 for route in routes}):
                    at_depth = [route for route in routes if len(route) == generation+1]
                    for index, oracle in enumerate(at_depth, 1):
                        item = numbered_route(Pedigree(names, links, parents, children, {}, "7.0"),
                                              "0", endpoint, generation, index, "birth")
                        self.assertEqual(item["total"], len(at_depth))
                        self.assertEqual(tuple(step["parent"] for step in item["path"]), oracle[1:])
            for person in doc["duplicates"]:
                for route in person["paths"]:
                    self.assertIn(("0", *(s["parent"] for s in route)), expected[person["id"]])


if __name__ == "__main__":
    unittest.main()
