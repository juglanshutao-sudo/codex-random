import copy
import json
from pathlib import Path
import tempfile
import unittest

from margin_anchor import ANNO, Finding, compare, load_json, migrate, new_file, original, snapshot

OLD, NEW = "urn:test:old", "urn:test:new"


def quote(s, **context):
    return {"type": "TextQuoteSelector", "exact": s, **context}


def pos(a, b):
    return {"type": "TextPositionSelector", "start": a, "end": b}


def annotation(selector):
    return {"type": "Annotation", "id": "urn:test:annotation", "body": {"value": "作者 📝"},
            "target": {"source": OLD, "selector": selector}}


def run(old, new, selectors, limit=12):
    return migrate(annotation(selectors), old, new, OLD, NEW, limit)


class Anchoring(unittest.TestCase):
    def test_w3c_quote_example23(self):
        sample = {"@context": ANNO, "id": "http://example.org/anno23", "type": "Annotation",
                  "body": "http://example.org/comment1", "target": {"source": "http://example.org/page1",
                  "selector": quote("anotation", prefix="this is an ", suffix=" that has some")}}
        text = "this is an anotation that has some text."
        row, updated = migrate(sample, text, "Intro. "+text, "http://example.org/page1", NEW, 12)
        self.assertEqual(row["status"], "confirmed")
        self.assertEqual(original(updated, NEW, "Intro. "+text)[0], 18)

    def test_w3c_position_example(self):
        row, upd = run("abcdefghijklmnopqrstuvwxyz", "abcdefghijklmnopqrstuvwxyz", pos(4,7))
        self.assertEqual(row["exact"], "efg")
        self.assertEqual(upd["target"]["selector"][1], pos(4,7))

    def test_unicode(self):
        old, new = "🌱é春。", "Вступ。🌱é春。"
        row, updated = run(old, new, pos(3, 4))
        self.assertEqual(row["selected"]["start"], new.index("春"))
        self.assertEqual(original(updated, NEW, new)[1], "春")

    def test_surviving_impostor(self):
        old = "A reviewed: approved.\nB reviewed: approved."
        row, updated = run(old, "B reviewed: approved.", pos(old.index("approved"),old.index("approved")+8))
        self.assertEqual((row["status"],row["candidate_count"],updated), ("review",1,None))

    def test_overlaps_and_preview_limit(self):
        row, updated = run("aa", "aaaa", pos(0,2), 2)
        self.assertEqual((row["status"],row["candidate_count"],updated),("ambiguous",3,None))
        self.assertEqual([r["start"] for r in row["candidates"]], [0,1])

    def test_same_prefix_distinct_suffix(self):
        old = "tag: word brown / tag: word green"
        s = quote("word",prefix="tag: ",suffix=" green")
        row, updated = run(old, "tag: word green / tag: word brown", s)
        self.assertEqual((row["status"],row["selected"]["start"]),("confirmed",5))
        self.assertEqual(updated["body"], annotation(s)["body"])

    def test_conflicting_contexts(self):
        row, updated = run("left:x:right", "left:x:changed and other:x:right", pos(5,6))
        self.assertEqual((row["status"],updated),("ambiguous",None))

    def test_source_validation(self):
        for s, status in [(pos(True,2),"invalid"), (pos(3,1),"invalid"), (pos(-1,2),"invalid"),
                          (pos(0,0),"invalid"), ([pos(0,2),quote("bc")],"invalid"),
                          (quote("a",prefix="q"),"invalid"),(quote("z"),"invalid"),
                          ([quote("a"),quote("b")],"unsupported"),([], "invalid"),
                          ({"type":"RangeSelector"},"unsupported"), (quote("",prefix="a"),"invalid")]:
            with self.subTest(s=s):
                self.assertEqual(run("abc","zabc",s)[0]["status"], status)

    def test_unparseable_identifier_isolated_to_one_annotation(self):
        valid = annotation(pos(0, 1))
        bad = dict(valid, id="http://[")
        result = compare([bad, valid], "x", "yx", {"source": OLD}, {"source": NEW}, 12)
        self.assertEqual([r["status"] for r in result["review"]], ["invalid", "confirmed"])
        self.assertEqual([a["id"] for a in result["page"]["items"]], [valid["id"]])

    def test_ambiguous_origin(self):
        row, updated = run("abc and abc","abc",quote("abc"))
        self.assertEqual((row["status"],updated),("ambiguous-origin",None))

    def test_lost_vs_context_mismatch(self):
        self.assertEqual(run("before painted","before carved",quote("painted"))[0]["status"],"lost")
        self.assertEqual(run("before painted","after painted",quote("painted",prefix="before "))[0]["status"],"review")

    def test_refinement_and_source_identity(self):
        a = annotation(quote("x",refinedBy=pos(0,1)))
        self.assertEqual(migrate(a, "x", "x", OLD, NEW,10)[0]["status"], "unsupported")
        a["target"] = {"source": "urn:other", "selector": quote("x")}
        self.assertEqual(migrate(a, "x", "x", OLD, NEW,10)[0]["status"], "foreign")
        a["target"] = [a["target"]]
        self.assertEqual(migrate(a, "x", "x", OLD, NEW,10)[0]["status"], "unsupported")

    def test_exact_empty_context_and_end_boundary(self):
        self.assertEqual(run("𝄞AB", "𝄞ABC",pos(2,3))[0]["selected"]["end"],3)

    def test_page_metadata_and_input_immutable(self):
        a = annotation(pos(0,1))
        a["creator"] = "urn:editor:alex"
        before = copy.deepcopy(a)
        b = compare([a], "X","QX",{"source":OLD},{"source":NEW}, 12)
        self.assertEqual(before,a)
        self.assertEqual(b["page"]["items"][0]["creator"],a["creator"])
        self.assertEqual(b["review"][0]["original_annotation"],before)
        self.assertTrue(b["page"]["id"].startswith("urn:uuid:"))

    def test_raw_snapshots_and_no_clobber(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"test"
            raw=b"\xef\xbb\xbfA\r\nB\r"
            new_file(p,raw)
            self.assertEqual(snapshot(p,OLD)[0],"A\nB\n")
            with self.assertRaises(FileExistsError): new_file(p,b"replaced")
            self.assertEqual(p.read_bytes(),raw)

    def test_nonstandard_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"a"
            for text in ('{"a":1,"a":2}', '{"a":NaN}'):
                p.write_text(text)
                with self.assertRaises(ValueError):load_json(p)
