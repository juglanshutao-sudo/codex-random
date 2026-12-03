"""Exercise the public file command and reopen its products with stdlib XML."""
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED

BASE=Path(__file__).resolve().parents[1]
OLD=BASE/"examples/narrated.epub"
NEW=BASE/"examples/revised.epub"
O="{http://www.idpf.org/2007/opf}"
S="{http://www.w3.org/ns/SMIL}"


def run(*args):
    return subprocess.run([sys.executable,str(BASE/"retake.py"),*map(str,args)],env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"},
                          capture_output=True,text=True)


def mutate(src,dst,name,initial,replacement):
    with ZipFile(src) as source, ZipFile(dst,"w") as result:
        for item in source.infolist():
            data=source.read(item)
            if item.filename==name:
                assert initial in data
                data=data.replace(initial,replacement)
            result.writestr(item,data)


class Workflow(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder=Path(self.temp.name)
        self.out=self.folder/"job"

    def test_reopen_all_audio_and_anchors(self):
        result=run(OLD,NEW,self.out)
        self.assertEqual(result.returncode,0,result.stderr)
        report=json.loads((self.out/"report.json").read_text())
        self.assertEqual(report["counts"],{"REUSE":8,"REVIEW":4,"RECORD":2})
        self.assertEqual(report["reused_seconds"],"9.545")
        rows=report["segments"]
        self.assertTrue(all(r["action"]=="REVIEW" for r in rows if r["text"] in ("Listen again.","Turn east.","Walk slowly.")))
        self.assertEqual(next(r for r in rows if "15 metres" in r["text"])["action"],"RECORD")
        with (self.out/"pickup.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual(set(r["new_anchor"] for r in csv.DictReader(f)),{r["target"] for r in rows})
        with ZipFile(self.out/"draft.epub") as draft, ZipFile(OLD) as original:
            self.assertIsNone(draft.testzip())
            self.assertEqual(draft.infolist()[0].filename,"mimetype")
            self.assertEqual(draft.infolist()[0].compress_type,ZIP_STORED)
            package=ET.fromstring(draft.read("EPUB/book.opf"))
            manifest={x.get("id"):x for x in package.find(O+"manifest")}
            targets=[]
            for ref in package.find(O+"spine"):
                item=manifest[ref.get("idref")]
                xhtml=item.get("href")
                chapter=ET.fromstring(draft.read("EPUB/"+xhtml))
                ids={e.get("id") for e in chapter.iter() if e.get("id")}
                smil=ET.fromstring(draft.read("EPUB/"+manifest[item.get("media-overlay")].get("href")))
                for par in smil.iter(S+"par"):
                    textref=par.find(S+"text").get("src")
                    filename,anchor=textref.split("#")
                    self.assertEqual(filename,xhtml)
                    self.assertIn(anchor,ids)
                    targets.append("EPUB/"+textref)
                    clip=next(r["clips"][0] for r in rows if r["target"]==targets[-1])
                    audio=par.find(S+"audio")
                    self.assertEqual((audio.get("clipBegin"),audio.get("clipEnd")),(clip["begin"],clip["end"]))
                    self.assertEqual(draft.read("EPUB/"+audio.get("src")),original.read(clip["audio"]))
            self.assertEqual(targets,[r["target"] for r in rows if r["action"]=="REUSE"])

    def test_missing_fragment_fails_without_writing(self):
        bad=self.folder/"invalid.epub"
        mutate(OLD,bad,"EPUB/sync1.smil",b"#scale",b"#absent")
        result=run(bad,NEW,self.out)
        self.assertEqual(result.returncode,2)
        self.assertIn("文字锚点",result.stderr)
        self.assertFalse(self.out.exists())

    def test_invalid_clock_fails(self):
        bad=self.folder/"clock.epub"
        mutate(OLD,bad,"EPUB/sync1.smil",b'clipBegin="00:00:00"',b'clipBegin="99:99:99"')
        self.assertEqual(run(bad,NEW,self.out).returncode,2)
        self.assertFalse(self.out.exists())

    def test_manual_chapter_mapping(self):
        renamed=self.folder/"renamed.epub"
        mutate(NEW,renamed,"EPUB/revised-1.xhtml",b"<title>Pier</title>",b"<title>Field notes</title>")
        first=run(OLD,renamed,self.out)
        self.assertEqual(first.returncode,0,first.stderr)
        r=json.loads((self.out/"report.json").read_text())
        self.assertTrue(all(x["action"]=="REVIEW" for x in r["segments"] if x["chapter"].endswith("1.xhtml")))
        mapping=self.folder/"chapter.json"
        mapping.write_text('{"EPUB/revised-1.xhtml":"EPUB/old-1.xhtml"}')
        result=run(OLD,renamed,self.folder/"resolved","--chapters",mapping)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)["counts"]["REUSE"],8)

    def test_inline_language_on_either_side(self):
        for name, old, new in (("old", OLD, NEW), ("new", NEW, OLD)):
            changed = self.folder/(name+".epub")
            chapter = "EPUB/old-1.xhtml" if name == "old" else "EPUB/revised-1.xhtml"
            mutate(old, changed, chapter, b"Watch the blue flag.", b'Watch the <span lang="fr">blue</span> flag.')
            args = (changed, new) if name == "old" else (new, changed)
            output = self.folder/("out-"+name)
            self.assertEqual(run(*args, output).returncode, 0)
            rows = json.loads((output/"report.json").read_text())["segments"]
            self.assertEqual(next(r["action"] for r in rows if r["text"]=="Watch the blue flag."), "REVIEW")

    def test_no_reuse_still_exports_new_anchor(self):
        new = self.folder/"changed.epub"
        with ZipFile(NEW) as src, ZipFile(new,"w") as dst:
            for entry in src.infolist():
                raw = src.read(entry)
                if entry.filename == "EPUB/revised-2.xhtml":
                    raw = raw[:raw.index(b"<body>")] + b"<body><p>New narration.</p></body></html>"
                dst.writestr(entry, raw)
        self.assertEqual(run(OLD, new, self.out).returncode, 0)
        with ZipFile(self.out/"draft.epub") as draft:
            for row in json.loads((self.out/"report.json").read_text())["segments"]:
                name, anchor = row["target"].split("#")
                self.assertIn(anchor, [node.get("id") for node in ET.fromstring(draft.read(name)).iter()])

    def test_complete_edition_and_stale_take(self):
        plan = BASE/"examples/editor/decisions.json"
        self.assertEqual(run(OLD,NEW,self.out,"--decisions",plan).returncode,0)
        report = json.loads((self.out/"report.json").read_text())
        self.assertEqual((report["unvoiced_count"],report["counts"]), (0,{"REUSE":10,"RECORDED":4}))
        with ZipFile(self.out/"draft.epub") as z:
            self.assertIsNone(z.testzip())
            anchors = [e.get("src") for name in z.namelist() if name.endswith(".smil")
                       for e in ET.fromstring(z.read(name)).iter(S+"text")]
            self.assertEqual(["EPUB/"+s for s in anchors], [r["target"] for r in report["segments"]])
            self.assertIn((plan.parent/"pickups.mp3").read_bytes(),
                          [z.read(name) for name in z.namelist() if name.endswith(".mp3")])
        spec = json.loads(plan.read_text())
        for failure in ("stale", "duplicate", "past-duration", "source-twice"):
            modified = json.loads(json.dumps(spec))
            if failure == "stale": modified["new_sha256"] = "0"*64
            elif failure == "duplicate": modified["decisions"].append(modified["decisions"][0])
            elif failure == "past-duration": modified["decisions"][-1]["end"]="10000s"
            else: modified["decisions"][0]["source"]=modified["decisions"][1]["source"]
            path=self.folder/(failure+".json")
            path.write_text(json.dumps(modified))
            (self.folder/"pickups.mp3").write_bytes((plan.parent/"pickups.mp3").read_bytes())
            self.assertEqual(run(OLD,NEW,self.folder/failure,"--decisions",path).returncode, 2)
            self.assertFalse((self.folder/failure).exists())

    def test_uncovered_mixed_text_in_reading_order(self):
        revised = self.folder/"mixed.epub"
        mutate(NEW,revised,"EPUB/revised-2.xhtml",b'<p id="new">Fold the map.</p>',
               b'<div>Intro <em>notice</em><p>Fold the map.</p> end.</div>')
        self.assertEqual(run(OLD,revised,self.out).returncode,0)
        rows = json.loads((self.out/"report.json").read_text())["segments"]
        self.assertEqual([r["text"] for r in rows if r["chapter"].endswith("2.xhtml")],
                         ["Cabin notes","Dim the lamp.","Intro","notice","Fold the map.","end.","Rest here."])
        self.assertTrue(all(r["action"]=="REVIEW" for r in rows if r["text"] in ("Intro","notice","end.")))

    def test_destination_collision_preserves_file(self):
        self.out.mkdir()
        note=self.out/"report.json"
        note.write_text("previous")
        self.assertEqual(run(OLD,NEW,self.out).returncode,2)
        self.assertEqual(note.read_text(),"previous")

    def test_crossing_unique_sentences(self):
        swapped=self.folder/"order.epub"
        mutate(NEW,swapped,"EPUB/revised-2.xhtml",b'<p id="signal">Dim the lamp.</p><p id="new">Fold the map.</p><p id="done">Rest here.</p>',
               b'<p id="done">Rest here.</p><p id="new">Fold the map.</p><p id="signal">Dim the lamp.</p>')
        self.assertEqual(run(OLD,swapped,self.out).returncode,0)
        rows=json.loads((self.out/"report.json").read_text())["segments"]
        self.assertEqual([r["action"] for r in rows if r["text"] in ("Dim the lamp.","Rest here.")],["REVIEW","REVIEW"])


if __name__=="__main__":
    unittest.main(verbosity=2)

