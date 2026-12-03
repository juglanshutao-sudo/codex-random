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
from replay import CONTEXT, Invalid, project

PALLET = "urn:epc:id:sscc:0614141.1234567890"
BASE = "urn:epc:id:sgtin:0614141.107346."
OTHER = "https://warehouse.example/other"
CASE, BOTTLE = BASE + "101", BASE + "1"
END = "2024-01-03T00:00:00Z"


def at(hour):
    return f"2024-01-02T{hour:02}:00:00Z"


def event(i, act, parent, children=None):
    e = dict(type="AggregationEvent", eventTime=at(i), eventTimeZoneOffset="+00:00", action=act, parentID=parent)
    if children is not None:
        e["childEPCs"] = children
    return e


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file = Path(self.tmp.name) / "events.json"

    def write(self, records):
        self.file.write_text(json.dumps({"type":"EPCISDocument", "schemaVersion":"2.0", "@context":CONTEXT,
                                        "epcisBody":{"eventList":records}}))
        return self.file

    def replay(self, records, pallet=PALLET, cutoff=END):
        return project([self.write(records)], pallet, cutoff)

    def serials(self, report):
        return [item["serial"] for item in report["manifest"]]

    def issues(self, report):
        return {d["code"] for d in report["diagnostics"]}

    def test_guideline_five_instants_and_reversed_document(self):
        path = ROOT / "examples/five-steps.jsonld"
        records = json.loads(path.read_text())["epcisBody"]["eventList"]
        # Independent hand ledger for all five guide steps plus the instant before packing.
        expected = [[], [101,102,103,104,105], [101,102,103,104,105], [101,102,103,104,105], [103,104,105], []]
        for rows in (records, records[::-1]):
            for hour, serials in zip(range(7, 13), expected):
                with self.subTest(hour=hour):
                    report = self.replay(rows, cutoff=at(hour))
                    self.assertEqual(self.serials(report), [BASE+str(i) for i in serials])
                    if hour >= 8:
                        self.assertEqual(report["status"], "replayed")

    def test_nested_hand_ledger_and_each_edge_source(self):
        r = project([ROOT/"examples/nested.jsonld"], PALLET, END)
        self.assertEqual(set(self.serials(r)), {BASE+str(i) for i in range(1,16)})
        for row in r["manifest"]:
            n = int(row["serial"].split(".")[-1])
            box = (n-1)//5
            self.assertEqual(row["path"], [PALLET, BASE+str(101+box), row["serial"]])
            self.assertEqual(row["packing_events"], ["https://warehouse.example/events/11",
                                                     f"https://warehouse.example/events/{8+box}"])

    def test_move_then_clear_parent_preserves_contents_of_case(self):
        records = [event(1, "ADD", CASE, [BOTTLE]), event(2,"ADD",PALLET,[CASE]), event(3,"DELETE",PALLET),
                   event(3,"ADD",OTHER,[CASE])]
        self.assertEqual(self.serials(self.replay(records)), [])
        self.assertEqual(self.serials(self.replay(records[::-1], OTHER)), [BOTTLE])
        self.assertEqual(self.serials(self.replay(records, CASE)), [BOTTLE])

    def test_emptied_container_never_becomes_a_serialized_leaf(self):
        r = self.replay([event(1,"ADD",CASE,[BOTTLE]), event(2,"ADD",PALLET,[CASE]), event(3,"DELETE",CASE,[])])
        self.assertEqual(self.serials(r), [])
        self.assertEqual(r["tree"][-1]["kind"], "container")

    def test_only_observations_and_class_quantities(self):
        r = project([ROOT/"examples/receiving-9.6.3.jsonld"], PALLET, END)
        self.assertEqual(self.serials(r), [])
        self.assertEqual(self.issues(r), {"class_quantities_excluded","observed_without_pack","root_without_packing_history"})
        self.assertEqual(r["journal"][0]["children"], [BASE+"2017", BASE+"2018"])

    def test_quantity_only_delete_does_not_clear(self):
        deletion = event(2,"DELETE",PALLET)
        deletion["childQuantityList"] = [{"epcClass":"urn:epc:class:lgtin:4012345.012345.998877","quantity":1}]
        r = self.replay([event(1,"ADD",PALLET,[CASE]),deletion])
        self.assertEqual(self.serials(r), [CASE])
        self.assertIn("class_quantities_excluded", self.issues(r))

    def test_ambiguous_equal_times_withhold_csv(self):
        for removal in (None, [CASE]):
            for rows in (False, True):
                records = [event(1,"ADD",PALLET,[CASE]),event(1,"DELETE",PALLET,removal)]
                r = self.replay(records[::-1] if rows else records)
                self.assertEqual(r["status"],"blocked")
                self.assertIn("equal_time_order_unknown",self.issues(r))
        p = subprocess.run([sys.executable, str(ROOT/"replay.py"), str(self.file), "--at",END,
                            "--pallet", PALLET, "--format","csv"],capture_output=True,text=True)
        self.assertEqual((p.returncode,p.stdout),(3,""))
        self.assertIn("equal_time_order_unknown", p.stderr)

    def test_nanos_and_equivalent_offsets(self):
        a,b = event(8,"ADD",PALLET,[CASE]), event(8,"DELETE",PALLET)
        a["eventTime"] = "2024-01-02T08:00:00.000000001Z"
        b["eventTime"] = "2024-01-02T10:00:00.000000002+02:00"
        self.assertEqual(self.serials(self.replay([b,a],cutoff=a["eventTime"])), [CASE])
        self.assertEqual(self.serials(self.replay([a,b],cutoff=b["eventTime"])), [])

    def test_oversubscribed_child_and_cycle_block(self):
        box = event(1,"ADD",PALLET,[CASE])
        self.assertIn("multiple_live_parents", self.issues(self.replay([box,event(2,"ADD",OTHER,[CASE])])))
        self.assertIn("cycle", self.issues(self.replay([box,event(2,"ADD",CASE,[PALLET])])))
        fixed = self.replay([box,event(2,"ADD",OTHER,[CASE]),event(3,"DELETE",OTHER,[CASE])])
        self.assertEqual(self.serials(fixed), [CASE])

    def test_duplicate_id_and_collision(self):
        e = dict(event(1,"ADD",PALLET,[CASE]), eventID="urn:test:packing")
        report = self.replay([e,e])
        self.assertEqual(report["coverage"]["duplicate_copies"],1)
        self.assertEqual(len(report["journal"][0]["sources"]),2)
        with self.assertRaisesRegex(Invalid,"conflicting payload"):
            self.replay([e, dict(e, childEPCs=[BOTTLE])])

    def test_disjoint_same_instant_edits(self):
        r = self.replay([event(1,"ADD",PALLET,[CASE]),event(2,"ADD",PALLET,[BOTTLE]),event(2,"DELETE",PALLET,[CASE])])
        self.assertEqual((r["status"], self.serials(r)), ("replayed",[BOTTLE]))

    def test_bad_data_is_not_an_empty_delete(self):
        for broken in [dict(event(1,"DELETE",PALLET),childEPCs=None), event(1,"ADD",PALLET,[]),
                       event(1,"ADD",PALLET,["urn:epc:class:lgtin:4012345.012345.998877"]),
                       dict(event(1,"ADD",PALLET,[CASE]),eventTime="2024-01-02T08:00:00")]:
            with self.assertRaises(Invalid):
                self.replay([broken])

    def test_anonymous_observe(self):
        row=event(1,"OBSERVE",PALLET,[CASE])
        del row["parentID"]
        r=self.replay([row])
        self.assertIn("observed_parent_unknown",self.issues(r))

    def test_declaration_blocks_and_context_override_rejected(self):
        r=self.replay([dict(event(1,"ADD",PALLET,[CASE]), errorDeclaration={"declarationTime":at(3)})])
        self.assertEqual(r["status"],"blocked")
        doc=json.loads(self.file.read_text())
        doc["@context"]=[CONTEXT,{"parentID":"https://wrong.example/"}]
        self.file.write_text(json.dumps(doc))
        with self.assertRaisesRegex(Invalid,"namespace prefixes"):
            project([self.file],PALLET,END)

    def test_review_ordinary_instance_urls(self):
        ids = ["https://warehouse.example/assets/00/part-A", "https://warehouse.example/assets/01/part-B"]
        report = self.replay([dict(event(8, "ADD", PALLET, ids), eventID="urn:test:pack")])
        self.assertEqual(report["status"], "replayed")
        self.assertEqual(self.serials(report), ids)
        self.assertEqual([r["packing_events"] for r in report["manifest"]], [["urn:test:pack"]] * 2)

    def test_sscc_digit_length_check_digit_and_urn(self):
        valid = "https://warehouse.example/resolver/00/106141412345678908"
        bad_check = valid[:-1] + "9"
        short = valid[:-1]
        urn = "urn:epc:id:sscc:0614141.1234567891"
        report = self.replay([event(8, "ADD", PALLET, [valid, bad_check, short, urn])])
        self.assertCountEqual(self.serials(report), [bad_check, short])
        self.assertCountEqual([d["parent"] for d in report["diagnostics"]], [valid, urn])

    def test_explicit_gs1_resolver_rejects_bad_sscc(self):
        with self.assertRaisesRegex(Invalid, "invalid SSCC"):
            self.replay([event(8, "ADD", PALLET, ["https://id.gs1.org/00/106141412345678909"])])

    def test_csv_process_output(self):
        p = subprocess.run([sys.executable, str(ROOT/"replay.py"), "examples/five-steps.jsonld","--at",at(11),
                            "--pallet",PALLET,"--format","csv"],cwd=ROOT,capture_output=True,text=True,check=True)
        rows=list(csv.DictReader(io.StringIO(p.stdout)))
        self.assertEqual([r["serial"] for r in rows],[BASE+"103",BASE+"104",BASE+"105"])
        self.assertEqual(json.loads(rows[0]["packing_events_json"]),["https://warehouse.example/events/8"])
        self.assertEqual(json.loads(rows[0]["path_json"]),[PALLET, BASE+"103"])


if __name__ == "__main__":
    unittest.main()
