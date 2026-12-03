import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as X

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from eaf_graph import Document, Invalid
from merge import merge

def raw(side):
    return (ROOT/"examples"/(side+".eaf")).read_bytes()

def edited(fn, side="base"):
    root = X.fromstring(raw(side))
    fn(root)
    return Document(X.tostring(root))

def add_child(root):
    order = root.find("TIME_ORDER")
    for n,ms in [("ts11","800"),("ts12","990")]:
        X.SubElement(order,"TIME_SLOT",TIME_SLOT_ID=n,TIME_VALUE=ms)
    tier = root.find("TIER[@TIER_ID='syllables']")
    obj = X.SubElement(X.SubElement(tier,"ANNOTATION"),"ALIGNABLE_ANNOTATION",
                       ANNOTATION_ID="a11",TIME_SLOT_REF1="ts11",TIME_SLOT_REF2="ts12")
    X.SubElement(obj,"ANNOTATION_VALUE").text="ver"

class ReviewTests(unittest.TestCase):
    def test_branch_collisions_keep_two_chains_and_intervals(self):
        docs = [Document(raw(s)) for s in ("base","A","B")]
        g,r = merge(docs,{"ann/a1/value":"A"})
        self.assertFalse(r["conflicts"])
        self.assertEqual(len(r["B_id_map"]),5)
        self.assertEqual(g["ann/a5_B"]["PREVIOUS_ANNOTATION"],"a4_B")
        self.assertEqual(g["ann/a4_B"]["ANNOTATION_REF"],"a3_B")
        self.assertEqual(g["ann/a3_B"]["TIME_SLOT_REF2"],"ts4_B")
        self.assertEqual(g["ann/a2"]["value"],"河流")
        self.assertEqual(g["slot/ts2"]["ms"],950)

    def test_xml_id_space_spans_slots_annotations_and_metadata(self):
        def add_slot(doc):
            X.SubElement(doc.find("TIME_ORDER"),"TIME_SLOT", TIME_SLOT_ID="x",TIME_VALUE="1600")
        def add_word(doc):
            tier = doc.find("./TIER[@TIER_ID='words']")
            for name,prev in [("x",None),("x_B","x")]:
                word = X.SubElement(X.SubElement(tier,"ANNOTATION"),"REF_ANNOTATION",
                                    ANNOTATION_ID=name,ANNOTATION_REF="a1")
                if prev:
                    word.set("PREVIOUS_ANNOTATION",prev)
                X.SubElement(word,"ANNOTATION_VALUE").text=name
        base = Document(raw("base"))
        g,report = merge([base,edited(add_slot),edited(add_word)],{})
        self.assertFalse(report["conflicts"])
        self.assertEqual(report["B_id_map"], {"ann/x":"ann/x_B_"})
        self.assertEqual(g["ann/x_B"]["PREVIOUS_ANNOTATION"],"x_B_")
        self.assertEqual(Document(base.render(g)).graph, g)
        for reserved in ("ts1","Symbolic_Association"):
            with self.assertRaisesRegex(Invalid,"global XML ID"):
                edited(lambda r:r.find(".//*[@ANNOTATION_ID='a1']").set("ANNOTATION_ID",reserved))

    def test_one_side_unchanged_and_equal_edits(self):
        base, a, b = [Document(raw(s)) for s in ("base","A","B")]
        for docs,expected in [([base,base,b],b),([base,a,base],a),([base,a,a],a)]:
            g,r=merge(docs,{})
            self.assertFalse(r["conflicts"])
            self.assertEqual(g,expected.graph)

    def test_disjoint_fields_commute(self):
        a=edited(lambda r:setattr(r.find(".//*[@ANNOTATION_ID='a1']/ANNOTATION_VALUE"),"text","River"))
        b=edited(lambda r:r.find(".//*[@TIME_SLOT_ID='ts2']").set("TIME_VALUE","900"))
        base=Document(raw("base"))
        left,r=merge([base,a,b],{})
        right,t=merge([base,b,a],{})
        self.assertFalse(r["conflicts"] or t["conflicts"])
        self.assertEqual(left,right)
        self.assertEqual(left["ann/a1"]["value"],"River")
        self.assertEqual(left["slot/ts2"]["ms"],900)

    def test_deleted_parent_and_edited_child(self):
        def remove(r):
            for t in r.findall("TIER"):
                for wrap in list(t): t.remove(wrap)
        base, a = Document(raw("base")), edited(remove)
        b = edited(lambda r:setattr(r.find(".//*[@ANNOTATION_ID='a2']/ANNOTATION_VALUE"),"text","支流"))
        docs=[base,a,b]
        _,r=merge(docs,{})
        self.assertEqual(r["conflicts"][0]["id"],"ann/a2/@entity")
        choices={"ann/a2/@entity":"B"}
        _,r=merge(docs,choices)
        c=r["conflicts"][0]
        self.assertEqual(c["reason"],"parent-reference")
        g,r=merge(docs,{**choices,c["id"]:"B"})
        self.assertFalse(r["conflicts"])
        self.assertEqual(g["ann/a1"]["value"],"river")
        self.assertEqual(g["ann/a2"]["value"],"支流")

    def test_combined_boundary_requires_repair(self):
        base=Document(raw("base"))
        a=edited(lambda r:r.find(".//*[@TIME_SLOT_ID='ts2']").set("TIME_VALUE","900"))
        b=edited(add_child)
        docs=[base,a,b]
        _,r=merge(docs,{})
        c=r["conflicts"][0]
        self.assertEqual(c["reason"],"parent-containment")
        for side,child,end in [("A",False,900),("B",True,1000)]:
            g,r=merge(docs,{c["id"]:side})
            self.assertFalse(r["conflicts"])
            self.assertEqual("ann/a11" in g,child)
            self.assertEqual(g["slot/ts2"]["ms"],end)

    def test_invalid_order_slot_and_media(self):
        with self.assertRaisesRegex(Invalid,"symbolic-order"):
            edited(lambda r:r.find(".//*[@ANNOTATION_ID='a5']").set("PREVIOUS_ANNOTATION","a5"),"A")
        with self.assertRaisesRegex(Invalid,"missing-slot"):
            edited(lambda r:r.find(".//*[@ANNOTATION_ID='a1']").set("TIME_SLOT_REF2","missing"))
        d=edited(lambda r:r.find(".//MEDIA_DESCRIPTOR").set("MEDIA_URL","file:///other.wav"))
        with self.assertRaisesRegex(Invalid,"media"):
            merge([Document(raw("base")),d,d],{})
        with self.assertRaisesRegex(Invalid,"DTD"):
            Document(b"<!DOCTYPE d>"+raw("base"))
        with self.assertRaisesRegex(Invalid,"expected an explicit"):
            edited(lambda r:r.find(".//TIME_SLOT").attrib.pop("TIME_VALUE"))

    def test_command_line_publication_and_checksum(self):
        def run(*args):
            return subprocess.run([sys.executable,str(ROOT/"accord.py"),*map(str,args)],capture_output=True,text=True)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); case=p/"initial.json"; reviewed=p/"reviewed.json"
            args=[ROOT/"examples"/(s+".eaf") for s in ("base","A","B")]
            self.assertEqual(run("start",*args,"-o",case).returncode,0)
            self.assertEqual(run("export",case,"-o",p/"pub").returncode,2)
            self.assertFalse((p/"pub").exists())
            report=json.loads(run("review",case).stdout)
            self.assertEqual(report["conflicts"][0]["where"]["B"]["ann/a1"]["interval_ms"],[0,950])
            self.assertEqual(run("choose",case,"ann/a1/value","A","-o",reviewed).returncode,0)
            self.assertEqual(run("export",reviewed,"-o",p/"pub").returncode,0)
            self.assertEqual(run("export",reviewed,"-o",p/"pub").returncode,2)
            pub=p/"pub"
            self.assertEqual(json.loads(run("review",pub/"case.json").stdout)["status"],"ready")
            reopened=json.loads(run("inspect",pub/"merged.eaf").stdout)
            self.assertEqual(reopened["entities"]["ann/a1"]["value"],"the river")
            self.assertEqual((pub/"merged.eaf").read_bytes(),(ROOT/"evidence/publication/merged.eaf").read_bytes())
            invalid=json.loads(reviewed.read_text())
            invalid["inputs"]["A"]["sha256"]="0"*64
            reviewed.write_text(json.dumps(invalid))
            self.assertEqual(run("review",reviewed).returncode,2)

    def test_handoff_query_and_tampering(self):
        def invoke(*args, code=0):
            out = subprocess.run([sys.executable,ROOT/"accord.py",*args],capture_output=True,text=True)
            self.assertEqual(out.returncode,code,out.stderr)
            return out.stdout
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            initial, chosen, bundle = p/"initial",p/"chosen",p/"bundle"
            invoke("start",*(ROOT/"examples"/(s+".eaf") for s in ("base","A","B")),"-o",initial)
            invoke("trace",initial,"ann/a1",code=2)
            invoke("choose",initial,"ann/a1/value","B","--note","保留 B 的句首形式","-o",chosen)
            invoke("export",chosen,"-o",bundle)
            self.assertEqual(json.loads(invoke("audit",bundle))["renames"],5)
            field = json.loads(invoke("trace",chosen,"ann/a1"))
            decisions = [e for e in field["events_in_application_order"] if e["action"]=="decision"]
            self.assertEqual(decisions[0]["note"],"保留 B 的句首形式")
            word = json.loads(invoke("trace",chosen,"ann/a5_B"))
            self.assertEqual(word["inputs"]["B"]["original_key"],"ann/a5")
            self.assertNotIn("B",json.loads(invoke("trace",chosen,"ann/a5"))["inputs"])
            slot = json.loads(invoke("trace",chosen,"slot/ts4_B"))
            self.assertIn({"entity":"ann/a5_B","distance":2},slot["affected_entities"])
            original = (bundle/"merged.eaf").read_bytes()
            (bundle/"merged.eaf").write_bytes(original.replace(b"River.",b"Changed."))
            invoke("audit",bundle,code=2)
            (bundle/"merged.eaf").write_bytes(original)
            provenance = json.loads((bundle/"provenance.json").read_text())
            provenance["decision_notes"]["ann/a1/value"]="changed"
            (bundle/"provenance.json").write_text(json.dumps(provenance))
            invoke("audit",bundle,code=2)
        # A pre-V3 publication has no notes; its handoff remains auditable.
        self.assertEqual(json.loads(invoke("audit",ROOT/"evidence/publication"))["decisions"],1)
