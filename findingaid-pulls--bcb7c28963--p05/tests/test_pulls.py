import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from findingaid import FindingAid, Problem, make_slip
from pulls import location_groups

HERE = Path(__file__).resolve().parents[1]
GOOD = HERE / "examples/harbor.xml"
BAD = HERE / "examples/needs-review.xml"
YORK = HERE / "examples/york-guide.xml"


def archive(units):
    source = '<ead xmlns="http://ead3.archivists.org/schema/"><archdesc level="collection"><did><unittitle>Collection</unittitle></did><dsc>' + units + '</dsc></archdesc></ead>'
    return FindingAid(io.StringIO(source))


def file_unit(identifier, containers):
    return f'<c id="{identifier}" level="file"><did><unittitle>{identifier}</unittitle>{containers}</did></c>'


def cli(*args):
    return subprocess.run([sys.executable, "-B", str(HERE / "pulls.py"), *map(str, args)],
                          text=True, capture_output=True)


class PullFlow(unittest.TestCase):
    def test_overlap_and_forward_links(self):
        result = make_slip(FindingAid(GOOD), ["prints", "proofs", "prints"])
        self.assertTrue(result["ready"])
        self.assertEqual(len(result["pulls"]), 1)
        trails = result["pulls"][0]["locations"]
        self.assertEqual(len(trails), 3)
        self.assertEqual([c["indicator"] for c in trails[-1]["containers"]], ["007", "6", "A"])
        self.assertEqual(trails[-1]["selected_by"], ["prints", "proofs"])
        self.assertIn("Staff review", trails[1]["access_notes"][0])
        self.assertEqual(trails[1]["containers"][0]["owner"], "@1.1")

    def test_same_indicator_two_boxes(self):
        result = make_slip(FindingAid(GOOD), ["@0"])
        self.assertEqual([p["physical_id"] for p in result["pulls"]], ["HSA0007", "HSA0088"])
        self.assertEqual(result["pulls"][-1]["locations"][0]["links"], ["same-did"])

    def test_real_guide_example_numbered(self):
        result = cli("pull", YORK, "papers")
        self.assertEqual(result.returncode, 0)
        for label in ["box 007", "folder 218", "1976-002 / 007 / 218", "air 6"]:
            self.assertIn(label, result.stdout)

    def test_accession_hierarchy_in_both_formats(self):
        xml = HERE / "examples/accession-levels.xml"
        result = cli("pull", xml, "air6", "--format", "json")
        path = json.loads(result.stdout)["pulls"][0]["locations"][0]["source_path"]
        self.assertEqual([(n["component"], n["level"], [u["value"] for u in n["unitids"]]) for n in path],
                         [("@0", "fonds", ["F0266"]), ("@1", "series", ["1976-002", "PP"]),
                          ("@1.1", "file", ["218"])])
        self.assertEqual(path[1]["unitids"][0]["localtype"], "accession")
        self.assertIn("@1 series [accession=1976-002, series=PP]", cli("pull", xml, "air6").stdout)
        self.assertIn("@1.1", cli("list", xml, "--query", "1976-002").stdout)

    def test_accession_numbers_bound_label_merges(self):
        branch = '<c level="subseries"><did><unitid localtype="accession">{}</unitid></did>{}</c>'
        loc = '<container localtype="box">007</container>'
        aid = archive(branch.format("A-01", file_unit("a", loc) + file_unit("b", loc))
                      + branch.format("A-02", file_unit("c", loc)))
        slip = make_slip(aid, ["@0"], trust_labels=True)
        self.assertTrue(slip["ready"])
        self.assertEqual([[l["id"] for l in p["locations"]] for p in slip["pulls"]], [["a", "b"], ["c"]])

    def test_container_and_description_have_different_owners(self):
        slip = make_slip(FindingAid(GOOD), ["letters"])
        loc = slip["pulls"][0]["locations"][0]
        self.assertEqual(loc["source_path"][-1]["id"], "letters")
        self.assertEqual(loc["physical_source_path"][-1]["id"], "posters")
        text = cli("pull", GOOD, "letters").stdout
        self.assertIn("Outer container declared at @1.1", text)

    def test_review_batches(self):
        result = cli("pull", BAD, "@0", "--format", "json")
        self.assertEqual(result.returncode, 2)
        data = json.loads(result.stdout)
        self.assertFalse(data["ready"])
        self.assertEqual([x["code"] for x in data["issues"]], ["BROKEN_PARENT", "MULTIPLE_PARENTS", "CYCLE"])
        self.assertEqual([x["physical_id"] for x in data["pulls"]], ["Q-99"])

    def test_label_merge_requires_explicit_scope(self):
        box = '<container localtype="box">2</container><container localtype="folder">1</container>'
        aid = archive(file_unit("a", box) + file_unit("b", box))
        blocked = make_slip(aid, ["@0"])
        self.assertEqual([d["code"] for d in blocked["issues"]], ["AMBIGUOUS_LABEL"]*2)
        allowed = make_slip(aid, ["@0"], trust_labels=True)
        self.assertEqual(len(allowed["pulls"]), 1)
        groups = list(location_groups(allowed["pulls"][0]))
        self.assertEqual(len(groups), 1)
        self.assertEqual([loc["id"] for loc in groups[0]], ["a", "b"])

    def test_barcode_conflict_even_with_unselected_sibling(self):
        a = '<container localtype="box" containerid="BC">01</container>'
        b = '<container localtype="box" containerid="BC">02</container>'
        result = make_slip(archive(file_unit("a", a) + file_unit("b", b)), ["a"])
        self.assertEqual(result["issues"][0]["code"], "PHYSICAL_CONFLICT")
        self.assertFalse(result["pulls"])

    def test_split_coverage_within_one_component(self):
        aid = archive(file_unit("a", '<container localtype="box" containerid="x">2</container><container parent="lost" localtype="folder">66</container>'))
        result = make_slip(aid, ["a"])
        self.assertFalse(result["pulls"])
        self.assertEqual(result["issues"][0]["code"], "BROKEN_PARENT")

    def test_duplicate_targets_and_unknown_selectors(self):
        aid = archive(file_unit("q", '<container id="duplicate" localtype="box">1</container>')
                      + file_unit("q", '<container id="duplicate" localtype="box">2</container>')
                      + file_unit("f", '<container parent="duplicate" localtype="folder">1</container>'))
        result = make_slip(aid, ["q", "f", "none"])
        self.assertEqual({i["code"] for i in result["issues"]}, {"AMBIGUOUS_SELECTOR", "UNKNOWN_SELECTOR", "DUPLICATE_ID"})

    def test_exact_and_discovery(self):
        result = cli("list", GOOD, "--query", "Proofs")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(len(result.stdout.splitlines()), 2)
        self.assertIn("@1.3", result.stdout)
        result = cli("pull", GOOD, "prints", "--exact")
        self.assertEqual(result.returncode, 2)
        self.assertIn("NO_CONTAINER", result.stdout)

    def test_output_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            origin = Path(temp) / "source.xml"
            origin.write_bytes(GOOD.read_bytes())
            result = cli("pull", origin, "posters", "-o", origin)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(origin.read_bytes(), GOOD.read_bytes())
            dest = Path(temp) / "slip"
            dest.write_text("retained")
            origin.write_text("<malformed")
            self.assertEqual(cli("pull", origin, "@0", "-o", dest).returncode, 1)
            self.assertEqual(dest.read_text(), "retained")

    def test_namespace_and_doctype(self):
        for xml, code in [("<ead><archdesc/></ead>", "FORMAT"),
                          ('<!DOCTYPE ead SYSTEM "external.dtd"><ead/>', "DOCTYPE")]:
            with self.assertRaises(Problem) as caught:
                FindingAid(io.StringIO(xml))
            self.assertEqual(caught.exception.code, code)


if __name__ == "__main__":
    unittest.main()
