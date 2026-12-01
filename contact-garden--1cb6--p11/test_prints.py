"""Black-box reprint and editable-vector checks (standard library only)."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

CLI=Path(__file__).with_name("contact_garden.py")
NS="{http://www.w3.org/2000/svg}"


def cli(out,*params):
    return subprocess.run([sys.executable,"-B",str(CLI),"--out",str(out),*params],
                          capture_output=True,text=True)


def shapes(path):
    doc=ET.parse(path)
    group=next(g for g in doc.iter(NS+"g") if g.get("id","").endswith("-growth"))
    return [(e.get("class"),e.get("d"),e.get("stroke-width")) for e in group.iter(NS+"path")]


class Prints(unittest.TestCase):
    def test_reprints_extension_and_isolation(self):
        with TemporaryDirectory() as work:
            d=Path(work)
            seed="海 & <tide>"
            for name,count in [("a",3),("b",3),("c",4)]:
                self.assertEqual(cli(d/name,"--seed",seed,"--count",str(count)).returncode,0)
            for f in (d/"a").iterdir():
                self.assertEqual(f.read_bytes(),(d/"b"/f.name).read_bytes())
            for f in sorted((d/"a").glob("[0-9]*.svg")):
                self.assertEqual(f.read_bytes(),(d/"c"/f.name).read_bytes())
            self.assertEqual(cli(d/"alt","--seed",seed,"--exposure","0","--pressure","0","--grain","0").returncode,0)
            self.assertEqual(cli(d/"new","--seed","different").returncode,0)
            for f in sorted((d/"a").glob("[0-9]*.svg")):
                self.assertEqual(shapes(f),shapes(d/"alt"/f.name))
                self.assertNotEqual(shapes(f),shapes(d/"new"/f.name))
            self.assertEqual(cli(d/"fern","--family","lace","--count","3").returncode,0)
            entries=json.loads((d/"fern"/"edition.json").read_text())
            self.assertEqual(len({m["contour_sha256"] for m in entries}),3)
            self.assertTrue(all(m["family"]=="lace" for m in entries))

    def test_links_and_metadata(self):
        with TemporaryDirectory() as work:
            out=Path(work)/"a"
            self.assertEqual(cli(out,"--paper","wide","--seed","海风").returncode,0)
            entries=json.loads((out/"edition.json").read_text())
            for svg in out.glob("*.svg"):
                doc=ET.parse(svg)
                ids=[node.get("id") for node in doc.iter() if "id" in node.attrib]
                self.assertEqual(len(ids),len(set(ids)))
                for node in doc.iter(NS+"use"):
                    self.assertTrue(node.get("href","").startswith("#"))
                    self.assertIn(node.get("href")[1:],ids)
            for e in entries:
                embedded=json.loads(ET.parse(out/e["file"]).find(NS+"metadata").text)
                self.assertEqual(embedded,{k:v for k,v in e.items() if k!="file"})
                self.assertEqual(embedded["size"],[850,620])
                self.assertEqual(embedded["seed"],"海风")

    def test_bad_input_and_output(self):
        with TemporaryDirectory() as work:
            d=Path(work)
            for opts in [("--seed","a\x7f"),("--seed",""),("--count","25"),("--count","0"),
                         ("--pressure","nan"),("--grain","-1"),("--exposure","1.1")]:
                self.assertEqual(cli(d/"no",*opts).returncode,2)
                self.assertFalse((d/"no").exists())
            existing=d/"existing"
            existing.mkdir()
            (existing/"unique").write_text("original")
            self.assertEqual(cli(existing).returncode,2)
            self.assertEqual(list(existing.iterdir()),[existing/"unique"])


if __name__=="__main__":
    unittest.main(verbosity=2)
