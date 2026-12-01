"""Independent oracles, public CLI recovery and export geometry checks. Run python -B verify.py."""
import csv
import hashlib
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from xml.etree import ElementTree as E

from probe_v0 import compare
from score import ScoreError, arrange, fresh, load

ROOT = Path(__file__).resolve().parent


def cmd(*args, expected=0):
    p = subprocess.run([sys.executable,"-B",str(ROOT/"stripwright.py"), *map(str,args)],
                       capture_output=True,text=True,check=False)
    if p.returncode!=expected:
        raise AssertionError((args,p.stdout,p.stderr,p.returncode))
    return p.stdout if not expected else p.stderr


def write_json(path,data):
    path.write_text(json.dumps(data),encoding="utf-8")


def filesums(folder):
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}


def tiny_oracle(notes,gap):
    possibilities = []
    for n in notes:
        t = n["tick"]
        w = n["window"]
        possibilities.append([t] if n["locked"] else [None,*range(max(0,t-w),t+w+1)])
    costs = []
    for seq in itertools.product(*possibilities):
        hits = [v for v in seq if v is not None]
        if all(y-x>=gap for x,y in zip(hits,hits[1:])):
            costs.append((seq.count(None),sum((x-n["tick"])**2 for n,x in zip(notes,seq) if x is not None)))
    return min(costs,default=None)


class Checks(unittest.TestCase):
    def test_exact_with_unlocked_and_locked_duplicated_onsets(self):
        count = 0
        d = fresh("oracle")
        for onsets in itertools.combinations_with_replacement(range(5),3):
            for mask in itertools.product((False,True),repeat=3):
                for gap in (1,2,3):
                    d["machine"]["gap_mm"] = 2*gap
                    d["notes"] = [dict(id=str(i),pitch="C5",tick=t,locked=mask[i],window=1)
                                  for i,t in enumerate(onsets)]
                    want = tiny_oracle(d["notes"],gap)
                    if want is None:
                        with self.assertRaises(ScoreError):
                            arrange(d)
                    else:
                        r = arrange(d)
                        self.assertEqual(want,(sum(n["final_tick"] is None for n in r),
                                             sum((n["delta_tick"] or 0)**2 for n in r)))
                    count += 1
        self.assertEqual(count,840)

    def test_v0_corpus_against_solver(self):
        d = fresh("v0")
        for mid in itertools.combinations(range(1,12),3):
            d["notes"] = [dict(id=str(i),pitch="D5",tick=t,locked=i in (0,4),window=1)
                          for i,t in enumerate((0,*mid,12))]
            rows = arrange(d)
            got = (sum(r["final_tick"] is None for r in rows), sum((r["delta_tick"] or 0)**2 for r in rows))
            self.assertEqual(got, compare(mid,12)[1])

    def test_arrange_reopen_and_recover(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            cmd("import-csv",ROOT/"examples/lantern.csv",p/"project.json")
            cmd("edit",p/"project.json","reply",p/"revision.json","--pitch","C#5")
            self.assertIn("reply",cmd("render",p/"revision.json",p/"failed",expected=2))
            self.assertFalse((p/"failed").exists())
            cmd("edit",p/"revision.json","reply",p/"omitted.json","--omit")
            cmd("render",p/"omitted.json",p/"first","--cap",1)
            cmd("render",p/"first/project.json",p/"again")
            self.assertEqual(filesums(p/"first"),filesums(p/"again"))
            self.assertIn("already exists",cmd("render",p/"omitted.json",p/"first",expected=2))
            self.assertEqual(filesums(p/"first"),filesums(p/"again"))
            rows=list(csv.DictReader((p/"first/changes.csv").read_text().splitlines()))
            self.assertEqual(next(r for r in rows if r["id"]=="reply")["result"],"user-omitted")
            for name in ("source.wav","arranged.wav"):
                with wave.open(str(p/"first"/name)) as w:
                    self.assertEqual((w.getnchannels(),w.getsampwidth()),(1,2))
                    self.assertGreater(w.getnframes(),11025)
                    self.assertTrue(any(w.readframes(w.getnframes())))

    def test_locks_and_exact_ceil(self):
        d = fresh("anchors")
        d["machine"]["gap_mm"] = 6.001
        d["notes"]=[dict(id=str(t),pitch="D4",tick=t,locked=True) for t in (0,3)]
        with self.assertRaisesRegex(ScoreError,"need 4"):
            arrange(d)
        d["machine"]["gap_mm"]=6
        self.assertEqual([r["final_tick"] for r in arrange(d)],[0,3])

    def test_recover_actual_pdf_circles_across_pages(self):
        import fitz
        from score import PITCHES
        d=load(ROOT/"examples/lantern.json")
        d["machine"]["reverse"]=True
        d["notes"]=[dict(n,id=f"{k}-{n['id']}",tick=n["tick"]+k*96) for k in range(7) for n in d["notes"]]
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            write_json(p/"test.json",d)
            cmd("render",p/"test.json",p/"bundle")
            b=p/"bundle"
            layout=json.loads((b/"layout.json").read_text())
            score=list(csv.DictReader((b/"changes.csv").read_text().splitlines()))
            expect=sorted((16+int(n["final_tick"])*3,41-(6.5+PITCHES.index(n["pitch"])*2)) for n in score if n["final_tick"])
            svg=E.parse(b/"strip.svg")
            circles=svg.findall(".//{*}circle")
            self.assertEqual(expect, sorted((float(q.attrib["cx"]),float(q.attrib["cy"])) for q in circles))
            self.assertEqual(len({q.attrib["id"] for q in circles}),len(expect))
            tiles=layout["segments"]
            self.assertTrue(all(a["end_um"]==b["start_um"] for a,b in zip(tiles,tiles[1:])))
            actual=[]
            with fitz.open(b/"pages.pdf") as pdf:
                self.assertGreater(len(pdf),1)
                for i,page in enumerate(pdf,1):
                    for drawing in page.get_drawings():
                        if [part[0] for part in drawing["items"]] != ["c"]*4:
                            continue
                        box=drawing["rect"]
                        x=(box.x0+box.x1)*25.4/144
                        y=(box.y0+box.y1)*25.4/144
                        self.assertAlmostEqual(box.width*25.4/72,2,places=3)
                        tile,=[s for s in tiles if s["page"]==i and s["page_origin_mm"][1] <= y <= s["page_origin_mm"][1]+41]
                        ox,oy=tile["page_origin_mm"]
                        actual.append((round(tile["start_um"]/1000+x-ox,3),round(y-oy,3)))
            self.assertEqual(sorted(actual),expect)


if __name__=="__main__":
    unittest.main(verbosity=2)
