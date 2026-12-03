import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from compare import compare
from replay import Invalid
from test_replay import PALLET, BASE, CASE, BOTTLE, OTHER, at, event

SHIFT = ROOT / "examples/repack-shift.jsonld"
PREFIX = "https://warehouse.example/assets/"


class CompareTests(unittest.TestCase):
    def compare_rows(self, rows, start=1, end=5):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "local.json"
            path.write_text(json.dumps(dict(type="EPCISDocument", schemaVersion="2.0", epcisBody=dict(eventList=rows))))
            return compare([path], PALLET, at(start), at(end))

    def test_shift_independent_serial_ledger(self):
        r = compare([SHIFT], PALLET, at(8), at(14))
        items = {row["serial"].removeprefix(PREFIX): row for row in r["items"]}
        expected = dict(moved="path_changed", stable="unchanged", returns="left_and_returned",
                        temporary="interval_only", new="end_only", inner="end_only")
        expected.update({"later-container":"start_only", "going-out":"start_only"})
        self.assertEqual({k:v["kind"] for k,v in items.items()}, expected)
        self.assertEqual((r["start"]["leaf_count"],r["end"]["leaf_count"]),(5,5))
        role = items["later-container"]["transitions"][0]
        self.assertEqual((role["basis"],role["changed_edges"]),("leaf_role_changed",[]))
        self.assertEqual(r["evidence"][role["parent_events"][0]]["parent"],PREFIX+"later-container")
        self.assertEqual(items["going-out"]["transitions"][0]["basis"], "previous_path_edge_removed")
        moved = items["moved"]
        self.assertEqual(moved["before"]["path"][1], PREFIX+"case-A")
        self.assertEqual(moved["after"]["path"][1], PREFIX+"case-B")
        self.assertCountEqual([e["effect"] for e in moved["transitions"][0]["changed_edges"]], ["added","removed"])
        self.assertEqual([t["change"] for t in items["temporary"]["transitions"]], ["entered_manifest","left_manifest"])
        self.assertEqual([t["change"] for t in items["returns"]["transitions"]], ["left_manifest","entered_manifest"])
        for evidence in r["evidence"].values():
            self.assertIn("#/epcisBody/eventList/",evidence["sources"][0])

    def test_nested_clear_only_proves_case_edge_removal(self):
        rows = [event(1,"ADD", CASE,[BOTTLE]),event(1,"ADD", PALLET,[CASE]),event(2,"DELETE",PALLET)]
        item, = self.compare_rows(rows)["items"]
        edge, = item["transitions"][0]["changed_edges"]
        self.assertEqual((item["serial"],edge["parent"],edge["child"],edge["effect"]),(BOTTLE,PALLET,CASE,"cleared"))

    def test_equal_boundary_and_reversed_range(self):
        r=compare([SHIFT],PALLET,at(10),"2024-01-02T12:00:00+02:00")
        self.assertEqual(r["counts"], {"unchanged":5})
        self.assertTrue(all(not row["transitions"] for row in r["items"]))
        with self.assertRaisesRegex(Invalid,"before"):
            compare([SHIFT],PALLET,at(11),at(10))

    def test_withhold_when_conflict_is_only_inside_interval(self):
        rows = [event(1,"ADD",PALLET,[CASE]),event(2,"ADD",OTHER,[CASE]),event(3,"DELETE",OTHER,[CASE])]
        r = self.compare_rows(rows)
        self.assertEqual((r["start"]["status"],r["end"]["status"],r["status"]),("replayed","replayed","blocked"))
        self.assertEqual((r["items"], r["first_block"]["time"]),([], "2024-01-02T02:00:00.000000000Z"))
        for start, end in ((1,2),(2,3)):
            self.assertEqual(self.compare_rows(rows,start,end)["status"],"blocked")

    def test_input_read_once_both_cutoffs_and_duplicate_sources(self):
        with patch("replay.read_doc", wraps=__import__("replay").read_doc) as read:
            r=compare([SHIFT],PALLET,at(0),at(20))
            self.assertEqual(read.call_count,1)
        self.assertEqual((r["status"],r["start"]["leaf_count"]),("qualified",0))
        doubled=compare([SHIFT,SHIFT],PALLET,at(0),at(20))
        self.assertEqual(doubled["items"],r["items"])
        self.assertTrue(all(len(e["sources"])==2 for e in doubled["evidence"].values()))

    def test_official_observation_projection_no_packing_delta(self):
        r=compare([ROOT/"examples/receiving-9.6.3.jsonld"],PALLET,"2013-06-08T00:00:00Z","2013-06-09T00:00:00Z")
        self.assertEqual((r["status"],r["items"]),("qualified",[]))
        self.assertIn("observed_without_pack",[d["code"] for d in r["end"]["diagnostics"]])
        observation, = r["evidence"].values()
        self.assertEqual(observation["action"],"OBSERVE")

    def test_real_cli_csv_and_block(self):
        args=[sys.executable,"-B",str(ROOT/"compare.py"),"--pallet",PALLET,"--from",at(8),"--to",at(14),"--format","csv"]
        p=subprocess.run(args+[str(SHIFT)], capture_output=True,text=True,check=True)
        rows=list(csv.DictReader(io.StringIO(p.stdout)))
        self.assertEqual(len(rows),8)
        self.assertEqual(next(r for r in rows if r["serial"]==PREFIX+"returns")["kind"],"left_and_returned")
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"conflict.json"
            doc=json.loads(SHIFT.read_text())
            doc["epcisBody"]["eventList"].append(event(8,"DELETE",PALLET,[PREFIX+"returns"]))
            path.write_text(json.dumps(doc))
            blocked=subprocess.run(args+[str(path)], capture_output=True,text=True)
        self.assertEqual((blocked.returncode,blocked.stdout),(3,""))
        self.assertIn("equal_time_order_unknown",blocked.stderr)

    def test_fresh_split_documents_and_reopen_uses_current_files(self):
        with tempfile.TemporaryDirectory() as folder:
            paths=[Path(folder)/name for name in ("original.json","new.json")]
            doc=json.loads(SHIFT.read_text())
            events=doc["epcisBody"]["eventList"]
            for path,rows in zip(paths, [events[:3][::-1],events[3:][::-1]]):
                doc["epcisBody"]["eventList"]=rows
                path.write_text(json.dumps(doc))
            def run():
                return compare(paths[::-1],PALLET,at(8),at(14))
            expected=compare([SHIFT],PALLET,at(8),at(14))
            self.assertEqual(run()["items"],expected["items"])
            doc["epcisBody"]["eventList"]=[event(11,"ADD",PALLET,[BASE+"999"])]
            paths[1].write_text(json.dumps(doc))
            revised=run()
            self.assertEqual(revised["counts"],{"end_only":1,"unchanged":5})
            self.assertIn(BASE+"999",[r["serial"] for r in revised["items"]])

    def test_round_trip_through_another_case_without_leaving_pallet(self):
        rows = [event(1,"ADD",PALLET,[CASE,OTHER]),event(1,"ADD",CASE,[BOTTLE]),
                event(1,"ADD",OTHER,[BASE+"2"]),event(2,"DELETE",CASE,[BOTTLE]),event(2,"ADD",OTHER,[BOTTLE]),
                event(3,"DELETE",OTHER,[BOTTLE]),event(3,"ADD",CASE,[BOTTLE])]
        r=self.compare_rows(rows)
        item=next(i for i in r["items"] if i["serial"]==BOTTLE)
        self.assertEqual(item["kind"],"same_path_changed_during_interval")
        self.assertEqual([t["change"] for t in item["transitions"]],["path_changed","path_changed"])
