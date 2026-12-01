import csv
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from paper import paper_files
from witness import analyse, RecordError
from test_export import run, NS
from test_witness import record


class CataloguePractice(unittest.TestCase):
    def test_assigned_numbers_on_absent_leaves_remain_searchable(self):
        result = run("locate","examples/nn241.json","--absent-folio","509")
        self.assertEqual(result.returncode,0,result.stderr)
        hit = json.loads(result.stdout)["hits"][0]["material"]
        self.assertEqual((hit["position"],hit["status"],hit["folio"]),(7,"missing",None))
        self.assertEqual(run("locate","examples/nn241.json","--folio","509").returncode,1)
        with tempfile.TemporaryDirectory() as d:
            packet = Path(d)/"extract"
            self.assertEqual(run("export","examples/nn241.json",packet).returncode,0)
            with (packet/"materials.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[6]["absent_folio"],"509")
            with (packet/"openings.csv").open() as f:
                last = list(csv.DictReader(f))[-1]
            self.assertEqual((last["verso_folio"],last["recto_folio"],last["missing_between"]),("508","510","7"))
            self.assertEqual(run("locate",packet/"input.json","--absent-folio","509").stdout,result.stdout)

    def test_duplicate_labels_are_all_retrievable(self):
        doc = record()
        doc["quires"][0]["leaves"][3]["folio"] = "22"
        with tempfile.TemporaryDirectory() as d:
            inp = Path(d)/"test.json"
            inp.write_text(json.dumps(doc))
            r = run("locate",inp,"--folio","22")
            self.assertEqual([h["material"]["position"] for h in json.loads(r.stdout)["hits"]],[3,4])

    def test_original_number_is_distinct_from_its_replacement(self):
        doc = record()
        doc["quires"][0]["leaves"][4]["original"]["absent_folio"] = "old 22"
        q = analyse(doc)["quires"][0]
        self.assertEqual(q["materials"][5]["absent_folio"],"old 22")
        doc["quires"][0]["leaves"][4]["absent_folio"] = "old 22"
        with self.assertRaisesRegex(RecordError,"absent_folio"):
            analyse(doc)

    def test_multiple_banks_and_cross_page_arrows(self):
        doc = record()
        q = doc["quires"][0]
        q["leaves"] = [dict(status="present",folio=str(i),material="unknown",sources=["bench"]) for i in range(1,27)]
        q["relations"] = [dict(ends=[str(i),str(27-i)],certainty="attested",sources=["bench"]) for i in range(1,14)]
        pages = list(paper_files(analyse(doc)))
        self.assertEqual(len(pages),5)
        all_edges = set()
        for file,data in pages:
            root = ET.fromstring(data)
            self.assertEqual(root.get("viewBox"),"0 0 210 297")
            found = root.findall(".//s:path[@data-relation]",NS)
            self.assertLessEqual(len(found),8)
            all_edges.update((e.get("data-from"),e.get("data-to")) for e in found)
        self.assertEqual(all_edges,{(str(i),str(27-i)) for i in range(1,14)})
        self.assertIn("l 1 1 1 -1",pages[0][1].decode())

    def test_attested_cannot_override_a_competing_proposal_silently(self):
        doc = record()
        rels = doc["quires"][0]["relations"]
        rels.append(dict(ends=["3","7"],certainty="proposed",sources=["guess"]))
        self.assertEqual(len(analyse(doc)["quires"][0]["relations"]),4)
        rels[-1]["certainty"] = "attested"
        with self.assertRaisesRegex(RecordError,"conflicts"):
            analyse(doc)

