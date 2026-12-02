from collections import Counter
import csv
from itertools import combinations, product
import json
from pathlib import Path
import tempfile
import unittest

from mets import read_issue, probe
from reconcile import read_sheet, score_pair, solve, crosswalk
from spreadledger import write_ledger

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT/"examples"


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.space = tempfile.TemporaryDirectory()
        self.addCleanup(self.space.cleanup)
        self.tmp = Path(self.space.name)
        self.raw = (EX/"defects.xml").read_text()
        self.sheet = read_sheet(EX/"defects.csv")

    def xml(self, raw):
        p = self.tmp/"issue.xml"
        p.write_text(raw)
        return read_issue(p)

    def test_real_issue_separates_extent_label_frame_and_asset_stem(self):
        issue = read_issue(EX/"national-tribune-18981110.xml")
        self.assertEqual((len(issue["pages"]),len(issue["files"])), (8,32))
        p, q = issue["pages"][:2]
        self.assertEqual((p["sequence"],p["label"],p["reel"],p["frame"],p["assets"][0]["locations"][0]["href"]),
                         ("1","","00211102366","529","0528.tif"))
        self.assertEqual(q["label"],"2")
        self.assertEqual(p["dmd_ids"],["pageModsBib1"])
        self.assertEqual(len(crosswalk(read_sheet(EX/"tribune-collation.csv"),issue["pages"])),8)
        self.assertFalse(issue["notices"])

    def test_defects_keep_optional_and_preexisting_gaps_apart(self):
        issue = self.xml(self.raw)
        rows = crosswalk(self.sheet, issue["pages"])
        self.assertEqual([r["status"] for r in rows],["matched","unplaced_source","source_gap","blank_omitted","ambiguous","ambiguous"])
        self.assertTrue(all(r["may_be_unmatched"] for r in rows[-2:]))
        self.assertEqual(issue["pages"][1]["source_candidates"],["L5","L6"])
        self.assertFalse(issue["pages"][1]["may_be_extra"])
        self.assertIn("Unknown FILEID lost",issue["pages"][1]["issues"])
        self.assertIn("File has no physical page: orphan",issue["notices"])

    def test_both_logical_link_mechanisms_and_contradictory_links(self):
        issue = self.xml(self.raw.replace('xlink:from="advert"','xlink:from="story"'))
        self.assertEqual(issue["pages"][0]["logical"][0]["evidence"], ["FILEID o1"])
        self.assertEqual(issue["pages"][1]["logical"][0]["evidence"], ["smLink"])
        self.assertTrue(any("Conflicting logical" in s for s in issue["notices"]))

    def test_frame_disagreement_and_source_gap_contradiction(self):
        issue = self.xml(self.raw)
        self.sheet[0]["label"] = "X"
        self.sheet[0]["source_status"] = "source_missing"
        row = crosswalk(self.sheet,issue["pages"])[0]
        self.assertEqual(row["status"], "contradiction")
        self.assertEqual(len(row["reasons"]),2)
        self.sheet[0]["frame"] = "2"
        self.assertEqual(crosswalk(self.sheet,issue["pages"])[0]["positions"],[])

    def test_sibling_orders_are_local_and_invalid_order_is_reported(self):
        sample = self.raw.replace('TYPE="section" LABEL="Main"','TYPE="section" ORDER="2" LABEL="Main"').replace(
            'TYPE="section" LABEL="Supplement"','TYPE="section" ORDER="1" LABEL="Supplement"')
        self.assertEqual(self.xml(sample)["pages"][0]["div_id"],"p2")
        bad = self.xml(sample.replace('ORDER="2" LABEL="Main"', 'ORDER="1" LABEL="Main"'))
        self.assertTrue(any("sibling ORDER" in s for s in bad["notices"]))
        self.assertEqual(bad["pages"][0]["div_id"],"p1")

    def test_bad_ids_maps_and_csv(self):
        for change in [('ID="f2"','ID="f1"'), ('TYPE="PHYSICAL"','TYPE="LOGICAL"')]:
            with self.assertRaises(ValueError):
                self.xml(self.raw.replace(*change))
        sheet = self.tmp/"bad.csv"
        sheet.write_text((EX/"defects.csv").read_text().replace("L2,Main","L1,Main"))
        with self.assertRaisesRegex(ValueError,"duplicate"):
            read_sheet(sheet)

    def test_local_assets_and_serialization(self):
        (self.tmp/"main-001.tif").touch()
        report = write_ledger(EX/"defects.xml",EX/"defects.csv",self.tmp/"out",self.tmp)
        with (self.tmp/"out"/"crosswalk.csv").open() as f:
            row = next(csv.DictReader(f))
        self.assertEqual(json.loads(row["assets"])[0]["locations"][0]["check"],"present")
        self.assertEqual(row["status"],"inspect_delivery")
        self.assertEqual(probe("../absent",self.tmp), "outside_root")
        self.assertEqual(probe("https://example.org/a",self.tmp),"external_or_nonlocal")
        self.assertEqual(report["pages"][0]["logical"][0]["path"],["Contents","Shipping report"])
        with self.assertRaisesRegex(ValueError,"already exists"):
            write_ledger(EX/"defects.xml",None,self.tmp/"out")

    def test_reproduction_order_invariant_to_file_section(self):
        changed = self.raw.replace('<file ID="f2"><FLocat xlink:href="supp-001.tif"/></file>', '')
        changed = changed.replace('<file ID="f1"', '<file ID="f2"><FLocat xlink:href="supp-001.tif"/></file><file ID="f1"')
        self.assertEqual(self.xml(changed)["pages"], self.xml(self.raw)["pages"])

    def test_alignment_matches_exhaustive_oracle(self):
        # Every nonempty binary label sequence of length <= 3 on either side.
        seqs = [seq for k in range(1,4) for seq in product("ab",repeat=k)]
        def record(v):
            return dict(section="",label=v,reel="",frame="")
        for a,b in product(seqs,repeat=2):
            src, pages = list(map(record,a)),list(map(record,b))
            paths = [()]
            for k in range(1,min(len(a),len(b))+1):
                for si,pj in product(combinations(range(len(a)),k),combinations(range(len(b)),k)):
                    if all(a[i]==b[j] for i,j in zip(si,pj)):
                        paths.append(tuple(zip(si,pj)))
            best = [set(p) for p in paths if len(p)==max(map(len,paths))]
            (srcs,delivs,ss,ds), mappings = solve(src,pages,with_examples=True)
            expected = {tuple(dict(p).get(i, -1) + 1 or None for i in range(len(a))) for p in best}
            shown = set(map(tuple, mappings["examples"]))
            self.assertTrue(mappings["complete"])
            self.assertEqual(shown, expected)
            self.assertEqual(len(shown), len(mappings["examples"]))
            for i in range(len(a)):
                self.assertEqual(srcs[i],sorted({j+1 for p in best for x,j in p if x==i}))
                self.assertEqual(ss[i],any(all(x!=i for x,_ in p) for p in best))
            for j in range(len(b)):
                self.assertEqual(delivs[j],sorted({i for p in best for i,y in p if y==j}))
                self.assertEqual(ds[j],any(all(y!=j for _,y in p) for p in best))

    def test_truncated_witnesses_and_frame_priority(self):
        def rec(label, frame=""):
            return dict(section="", label=label, reel="R" if frame else "", frame=frame)
        _, many = solve([rec("x")]*3, [rec("x")]*8, with_examples=True)
        self.assertFalse(many["complete"])
        self.assertEqual(len(set(map(tuple, many["examples"]))), 8)
        for path in many["examples"]:
            self.assertEqual(sorted(set(path)), path)
        _, anchored = solve([rec("1","A"),rec("2"),rec("2")],
                            [rec("2"),rec("2"),rec("X","A")], with_examples=True)
        self.assertEqual(anchored, {"complete": True, "examples": [[3, None, None]]})
