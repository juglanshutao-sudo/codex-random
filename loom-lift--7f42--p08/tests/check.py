"""Reopen the CLI's exports with independent readers and test known weaving cases."""
import base64
import csv
from hashlib import sha1
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from floats import runs


def check_packet():
    fixtures = ROOT / "examples"
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        def compile(name, mode="repeat", limit=2, output=None, success=True):
            source = fixtures / (name + ".wif")
            out = work / (output or name)
            result = subprocess.run([sys.executable, str(ROOT / "loom_lift.py"), str(source),
                                     "--out", str(out), "--limit", str(limit), "--mode", mode],
                                    text=True, capture_output=True)
            assert (result.returncode == 0) == success, (result.stdout, result.stderr)
            return out, result
        for name, size in [("plain", 1), ("twill", 2), ("twill-sinking", 2), ("weaveDraft-twill", 2)]:
            folder, _ = compile(name)
            info = json.loads((folder / "summary.json").read_text())
            assert [s["maximum"] for s in info["float_stats"].values()] == [size]*4
            root = ET.parse(folder / "drawdown.svg")
            png = root.find('.//{http://www.w3.org/2000/svg}image')
            raw = png.attrib['{http://www.w3.org/1999/xlink}href'].split(',')[1]
            with Image.open(BytesIO(base64.b64decode(raw))) as image:
                assert image.size == (info["ends"], info["picks"])
                for p in range(image.height):
                    for e in range(image.width):
                        expected = (e + p) % 2 == 0 if size == 1 else (e-p) % 4 in (0,1)
                        assert (image.getpixel((e,p)) == 37) == expected, (name,p,e)
            print(f"{name}: reopened SVG pixels {image.size}, all 4 maxima = {size}")
        for mode in ("repeat", "finite"):
            folder, _ = compile("seam", mode=mode, output=mode)
            with (folder/"floats.csv").open(newline="") as f:
                rows = list(csv.DictReader(f))
            found = [r for r in rows if r["face"] == "front" and r["yarn"] == "warp"]
            if mode == "repeat":
                assert len(found) == 1 and [found[0][k] for k in ("thread","from_crossing","to_crossing","length","location")] == ["1","4","1","3","seam"]
            else:
                assert not found
        print("Seam-only warp-front alert: end 1, pick 4 through pick 1, length 3; finite count 0")
        folder, failed = compile("conflict", success=False)
        assert not folder.exists() and "pick 2, shaft 1, first end 1" in failed.stderr
        print(failed.stderr.strip())
        folder, _ = compile("point-sampler")
        with (folder/"picks.csv").open(newline="") as f:
            picks = list(csv.DictReader(f))
        assert len(picks) == 21
        for pick, raised in [(1,"1 2"), (20,"2 3"), (21,"3 4")]:
            assert picks[pick-1]["raised_shafts"] == raised
        pdf = folder / "pick-sheet.pdf"
        pages = subprocess.check_output(["pdftotext","-layout", str(pdf),"-"],text=True).split("\f")
        assert len(pages) == 3 and not pages[-1].strip()
        for page, start, end in [(pages[0],1,20),(pages[1],21,21)]:
            numbers = [int(n) for n in re.findall(r"^\s*(\d+)\s+\S+.*$", page, re.M)
                       if n.isdecimal()]
            # Exclude the metadata line which also begins with a number.
            assert numbers[1:] == list(range(start,end+1)), numbers
        print("PDF reopened with Poppler: page 1 picks 1..20, page 2 pick 21; CSV lifts matched 1/20/21")
        prev = pdf.read_bytes()
        _, failed = compile("plain", output="point-sampler", success=False)
        assert "already exists" in failed.stderr and pdf.read_bytes() == prev
        print("Existing packet preserved, conflict left no output")
        source = (fixtures / "weaveDraft-twill.wif").read_bytes()
        assert sha1(f"blob {len(source)}\0".encode()+source).hexdigest() == "bf68715eb9494ab2c4763178de072f95a3147524"
        print("External WIF matches CRAN mirror's published Git blob bf68715e")


def check_runs():
    cases = 0
    for n in range(1,9):
        for bits in product((0,1), repeat=n):
            spans = list(runs(bits,True))
            if len(set(bits)) == 1:
                assert spans == [(bits[0],1,n,None,"unbounded")]
                continue
            expected = []
            for i, value in enumerate(bits):
                if value != bits[i-1]:
                    j = i + 1
                    while bits[j % n] == value:
                        j += 1
                    expected.append((value,i+1,(j-1)%n+1,j-i,"seam" if j>n else "within"))
            assert sorted(spans) == sorted(expected)
            cases += 1
    print(f"Repeat joins: {cases} mixed bit patterns + 16 constant lines, lengths 1..8")


if __name__ == "__main__":
    check_packet()
    check_runs()
