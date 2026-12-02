"""Exercise the normal authoring commands and inspect actual printed ink with Poppler."""
import copy
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from proof import export_pdf

NS = "{http://www.w3.org/2000/svg}"
XLINK = "{http://www.w3.org/1999/xlink}href"


def command(*args, succeeds=True, env=None):
    p = subprocess.run([sys.executable, "-B", str(ROOT/"volvelle.py"), *map(str, args)],
                       capture_output=True, text=True, env=env)
    if p.returncode != (0 if succeeds else 2):
        raise AssertionError(f"{args[0]} exit {p.returncode}: {(p.stderr or p.stdout)[-240:]}")
    return p


def paper(packet, number):
    raw = subprocess.check_output(["pdftoppm", "-r", "152.4", "-f", str(number), "-l", str(number),
                                   "-singlefile", "-png", str(packet/"print.pdf")])
    return Image.open(io.BytesIO(raw)).convert("RGB")


class PrintedIdentity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.work = Path(cls.tmp.name)
        cls.source = json.loads((ROOT/"examples/cabinet.json").read_text())
        for form in ("NFC", "NFD"):
            norm = lambda s: unicodedata.normalize(form, s)
            d = copy.deepcopy(cls.source)
            d.update(title=norm("한지 색견본"), subtitle=norm("Café 한지"))
            d["entries"][0] = {"key": norm("한지"), "value": norm("청색 · Café")}
            src = cls.work/(form+".json")
            src.write_text(json.dumps(d, ensure_ascii=False))
            command("build", src, "-o", cls.work/form)
            command("check", cls.work/form)

    def test_equivalence_is_printed_in_both_pages_and_previews(self):
        packets = [self.work/f for f in ("NFC","NFD")]
        for name in ("face.svg", "wheel.svg"):
            self.assertEqual((packets[0]/name).read_bytes(), (packets[1]/name).read_bytes(), name)
        for page in (1,2):
            a,b = [paper(packet,page) for packet in packets]
            self.assertIsNone(ImageChops.difference(a,b).getbbox(),f"PDF page {page}")
        for name in ("assembled.png","all-stops.png"):
            with Image.open(packets[0]/name) as a, Image.open(packets[1]/name) as b:
                self.assertIsNone(ImageChops.difference(a.convert("RGB"),b.convert("RGB")).getbbox(), name)
        with tempfile.TemporaryDirectory() as td:
            same = Path(td)/"equivalent"
            shutil.copytree(packets[0],same)
            shutil.copyfile(packets[1]/"source.json",same/"source.json")
            command("check",same)
        original = json.loads((self.work/"NFD.json").read_text())
        self.assertEqual(json.loads((packets[1]/"source.json").read_text()),original)
        edited, undone = self.work/"edited.json", self.work/"undone.json"
        command("edit", packets[1]/"source.json","--set","1","替代","B","-o",edited)
        command("edit", edited, "--undo", "-o", undone)
        self.assertEqual(json.loads(undone.read_text()),original)

    def test_both_heading_fields_are_bound_to_source(self):
        for key, new in (("title","工艺目录"), ("subtitle","MATERIAL B")):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as td:
                folder = Path(td)/"copy"
                shutil.copytree(ROOT/"sample",folder)
                d = json.loads((folder/"source.json").read_text())
                d[key] = new
                (folder/"source.json").write_text(json.dumps(d))
                command("check",folder,succeeds=False)
                command("build",folder/"source.json","-o",Path(td)/"rebuilt")
                command("check",Path(td)/"rebuilt")
                self.assertIsNotNone(ImageChops.difference(paper(folder,1),paper(Path(td)/"rebuilt",1)).getbbox())

    def test_forged_labels_and_missing_printed_ink(self):
        for kind in ("claimed-source","conflicting-link","hidden","hidden-subtitle","removed","overprinted","altered-outline"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as td:
                folder = Path(td)/"copy"
                shutil.copytree(self.work/"NFC",folder)
                src = folder/"source.json"
                d = json.loads(src.read_text())
                svg = ET.parse(folder/"face.svg")
                face = svg.getroot()
                heading = next(g for g in list(face) if g.get("aria-label")==d["title"])
                if kind=="claimed-source":
                    d["title"]="伪标题"
                    heading.set("aria-label",d["title"])
                    face.find(NS+"title").text=d["title"]+" · face"
                    src.write_text(json.dumps(d))
                elif kind=="conflicting-link":
                    heading[0].set(XLINK,heading[-1].get("href"))
                elif kind=="hidden":
                    heading.set("opacity","0")
                elif kind=="hidden-subtitle":
                    sub = next(g for g in list(face) if g.get("aria-label")==d["subtitle"])
                    sub.set("opacity","0")
                elif kind=="removed":
                    face.remove(heading)
                elif kind=="overprinted":
                    ET.SubElement(face, NS+"rect",x="53",y="149",width="104",height="14",fill="#f8f6ec")
                else:
                    a=face.find(".//*[@id='%s']" % heading[0].get("href")[1:])
                    b=face.find(".//*[@id='%s']" % heading[-1].get("href")[1:])
                    a.set("d",b.get("d"))
                svg.write(folder/"face.svg",encoding="utf-8")
                (folder/"print.pdf").unlink()
                export_pdf(folder)
                command("check",folder,succeeds=False)

    def test_unmodified_edition_and_portable_custom_font(self):
        missing = dict(os.environ,VOLVELLE_FONT="/missing/not-installed.otf")
        command("check", ROOT/"sample",env=missing)
        font_info = subprocess.check_output(["fc-match","-f","%{file}\n%{index}","Noto Serif CJK JP"],
                                            text=True,stderr=subprocess.DEVNULL).splitlines()
        self.assertEqual(len(font_info),2)
        folder=self.work/"custom-font"
        custom=dict(os.environ,VOLVELLE_FONT=font_info[0],VOLVELLE_FONT_INDEX=font_info[1])
        command("build",self.work/"NFC.json","-o",folder,env=custom)
        command("check",folder,env=missing)
        self.assertNotEqual(json.loads((folder/"edition.json").read_text())["outline_font"],
                            json.loads((self.work/"NFC"/"edition.json").read_text())["outline_font"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
