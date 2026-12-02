from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

from frieze import Motif, catalogue, read_motif, register

ROOT=Path(__file__).resolve().parents[1]

class RegisterTests(unittest.TestCase):
    def test_marks_follow_the_transformed_axes(self):
        tree = ET.fromstring(register(read_motif(ROOT/"motifs/moth.svg")))
        for clip in tree.findall(".//*[@clip-path]"):
            key = clip.get("clip-path").removeprefix("url(#register-").removesuffix(")")
            markers = {e.get("data-guide") for e in clip if e.get("data-guide")}
            expected = {"p1":set(),"p11g":{"glide"},"p1m1":{"cross"},"p11m":{"spine"},
                        "p2":{"turn"},"p2mg":{"turn","glide","cross"},
                        "p2mm":{"spine","cross","turn"}}
            self.assertEqual(markers,expected[key])
            centers = [int(e.get("cx")) for e in clip if e.get("data-guide")=="turn"]
            if centers:
                first=3 if key=="p2mg" else 28
                self.assertEqual(centers,list(range(first,400,50)))

    @unittest.skipUnless(shutil.which("inkscape"),"Inkscape measures printed glyph bounds")
    def test_wide_fields_stay_clear_of_portrait(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            env = dict(os.environ, XDG_CONFIG_HOME=str(tmp/"config"),XDG_CACHE_HOME=str(tmp/"cache"))
            for a,b in [("W"*20,"W"*36),("寬"*20,"標"*36),("œ"*20,"Æ"*36)]:
                motif = Motif(a,b,read_motif(ROOT/"motifs/briar.svg").paths)
                page=tmp/"page.svg"
                page.write_text(catalogue(motif,22),encoding="utf-8")
                tree=ET.parse(page)
                run=subprocess.run(["inkscape",str(page),"--query-all"],env=env,check=True,
                                   capture_output=True,text=True)
                bounds = {v[0]:list(map(float,v[1:])) for line in run.stdout.splitlines()
                          if len(v:=line.split(","))==5}
                edge=bounds["portrait"][0]
                for prefix,raw in (("title-",a),("species-",b)):
                    lines=[i for i in bounds if i.startswith(prefix)]
                    self.assertEqual("".join(tree.find(f".//*[@id='{i}']").text for i in lines),raw)
                    self.assertTrue(all(bounds[i][0]+bounds[i][2] < edge-8 for i in lines))
                    if len(lines)>1:
                        self.assertLess(bounds[lines[0]][1]+bounds[lines[0]][3],bounds[lines[1]][1])
