import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from ringplan import Board, Ring, InventoryError, SearchLimit, allocate, parse
from press import export

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT/"examples/copper-beech.json"


def table(folder, name):
    with (folder/name).open(newline="") as f:
        return list(csv.DictReader(f))


class Packet(unittest.TestCase):
    def test_published_AAW_card(self):
        r = Ring("AAW", "maple", 12, 76.2, 50.8, 19.05, 0, 0)
        for mm, inches in zip((r.width, r.long, r.short), (1.068, 1.608, 1.035)):
            self.assertAlmostEqual(mm/25.4, inches, delta=.0005)

    def test_containment_closure_and_actual_size_on_disk(self):
        design = json.loads(INPUT.read_text())
        with tempfile.TemporaryDirectory() as tmp:
            export(INPUT, Path(tmp))
            cards = table(Path(tmp), "cut-list.csv")
            for v, card, path in zip(design["rings"], cards, sorted(Path(tmp).glob("*.svg")), strict=True):
                svg = ET.parse(path).getroot()
                w, h = map(float, (svg.get("width")[:-2], svg.get("height")[:-2]))
                self.assertEqual(list(map(float, svg.get("viewBox").split())), [0, 0, w, h])
                self.assertTrue(svg.get("width").endswith("mm") and svg.get("height").endswith("mm"))
                circle = svg.find("{*}circle")
                center = tuple(float(circle.get(k)) for k in ("cx","cy"))
                pieces = [[tuple(map(float, v.split(","))) for v in p.get("points").split()]
                          for p in svg.findall("{*}polygon")]
                self.assertEqual(len(pieces), v["segments"])
                for i, (a,b,c,d) in enumerate(pieces):
                    self.assertEqual((b,c), (pieces[(i+1)%len(pieces)][0], pieces[(i+1)%len(pieces)][3]))
                    self.assertTrue(all(0 <= x <= w and 0 <= y <= h for x,y in (a,b,c,d)))
                    mid = tuple((x+y)/2 for x,y in zip(a,b))
                    self.assertAlmostEqual(math.dist(center, mid), v["outer_radius_mm"]+v["allowance_mm"], places=5)
                    self.assertAlmostEqual(math.dist(center, c), max(0, v["inner_radius_mm"]-v["allowance_mm"]), places=5)
                    self.assertAlmostEqual(math.dist(a,b), float(card["long_mm"]), places=5)
                    self.assertAlmostEqual(math.dist(c,d), float(card["short_mm"]), places=5)

    def test_inventory_witness_from_edges_instead_of_debit(self):
        data = json.loads(INPUT.read_text())
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            export(INPUT, folder)
            cuts = table(folder, "piece-positions.csv")
            batches = table(folder, "batches.csv")
            boards = {s["id"]: s for s in data["boards"]}
            rings = {s["id"]: s for s in data["rings"]}
            for ring_id, r in rings.items():
                self.assertEqual(sorted(int(p["piece"]) for p in cuts if p["ring"] == ring_id),
                                 list(range(1, r["segments"]+1)))
            for b in table(folder,"stock.csv"):
                row = boards[b["board"]]
                cursor = row["trim_each_end_mm"]
                for run in (a for a in batches if a["board"] == b["board"]):
                    self.assertAlmostEqual(cursor,float(run["start_mm"]))
                    self.assertEqual(rings[run["ring"]]["species"],row["species"])
                    w = float(run["rip_to_mm"])
                    self.assertLessEqual(w, row["width_mm"])
                    self.assertLessEqual(float(run["plane_to_mm"]),row["thickness_mm"])
                    prev = None
                    for p in (p for p in cuts if p["batch"] == run["batch"]):
                        a,bottom = float(p["top_start_mm"]),float(p["bottom_start_mm"])
                        c,d = float(p["top_end_mm"]),float(p["bottom_end_mm"])
                        # The physical blade width is the perpendicular separation of two cut faces.
                        factor = w/math.hypot(w,bottom-a)
                        if prev is None:
                            self.assertAlmostEqual((min(a,bottom)-cursor)*factor,data["kerf_mm"],places=6)
                        else:
                            self.assertAlmostEqual((a-prev[0])*factor,data["kerf_mm"],places=6)
                            self.assertAlmostEqual((bottom-prev[1])*factor,data["kerf_mm"],places=6)
                        prev = (c,d)
                    cursor = float(run["end_mm"])
                    air = (cursor-data["kerf_mm"]-max(prev))*factor-data["kerf_mm"]
                    self.assertGreaterEqual(air,-1e-8)
                    self.assertLess(air,.00101)
                self.assertAlmostEqual(cursor + float(b["balance_mm"]) + row["trim_each_end_mm"], row["length_mm"])
                self.assertGreaterEqual(float(b["balance_mm"]),0)

    def test_rectangular_one_piece_threshold_and_species(self):
        # Three squares' diagonal half-blocks make a four-piece foot only if there are four pieces.
        # Reference one triangle's bounding rectangle: 40 mm long, two kerfs at 45°, one square.
        r = Ring("square","ash",4,20,0,6,0,0)
        required = 40 + 2*math.sqrt(2)*2 + 2
        boards = [Board(str(i),"ash",math.ceil(required*1000)/1000,21,6,0) for i in range(4)]
        self.assertEqual(sum(n for i,n in allocate([r],boards,2)[0][r]),4)
        for bad in (Board("x","oak",100,21,6,0),Board("x","ash",100,19,6,0),
                    Board("x","ash",100,21,5,0),Board("x","ash",required-.001,21,6,0)):
            with self.assertRaises(InventoryError):
                allocate([r],boards[:-1]+[bad],2)
        with self.assertRaises(SearchLimit):
            allocate([r],boards,2,limit=1)

    def test_frontdoor_rejects_and_preserves_packet(self):
        with tempfile.TemporaryDirectory() as tmp:
            out, src = Path(tmp)/"plan", Path(tmp)/"in.json"
            cmd = [sys.executable,"-B",str(ROOT/"press.py"),str(src),str(out)]
            data = json.loads(INPUT.read_text())
            data["kerf_mm"] = float("nan")
            src.write_text(json.dumps(data))
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertFalse(out.exists())
            data["kerf_mm"] = 500
            src.write_text(json.dumps(data))
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,3)
            self.assertFalse(out.exists())
            src.write_bytes(INPUT.read_bytes())
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            before = {f.name:f.read_bytes() for f in out.iterdir()}
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertEqual(before,{f.name:f.read_bytes() for f in out.iterdir()})
            saved = ROOT/"examples/packet"
            self.assertEqual(before,{f.name:f.read_bytes() for f in saved.iterdir()})

    def test_malformed_units_and_identity(self):
        for key, value in (("segments",True), ("id","../../ring"), ("phase_deg",360),
                           ("height_mm",0),("inner_radius_mm",44),("outer_diameter_mm",80)):
            data=json.loads(INPUT.read_text())
            data["rings"][0][key]=value
            with self.assertRaises(ValueError):
                parse(data)
