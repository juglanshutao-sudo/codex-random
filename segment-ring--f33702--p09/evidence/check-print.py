"""Optional print proof. Requires Poppler pdftoppm and Pillow."""
from pathlib import Path
import subprocess
import tempfile
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as work:
    prefix = Path(work)/"page"
    subprocess.run(["pdftoppm", "-r", "101.6", "-png", ROOT/"examples/wide-rim-A4.pdf", prefix], check=True)
    pages = [Image.open(path).convert("RGB") for path in sorted(Path(work).glob("page-*.png"))]
    assert len(pages) == 4
    for p in pages:
        ticks = [x for x in range(270) if min(p.getpixel((x,1124))) < 180]
        # Poppler rounds stroke coverage differently between versions. Cluster the tick pixels.
        groups = [[ticks[0]]]
        for x in ticks[1:]:
            if x > groups[-1][-1]+1:
                groups.append([])
            groups[-1].append(x)
        assert len(groups) == 2
        delta = sum(groups[1])/len(groups[1]) - sum(groups[0])/len(groups[0])
        assert abs(delta-200) < 1, delta

    def check_pair(i, box1, j, box2):
        crop1 = pages[i].crop(tuple(4*x for x in box1))
        crop2 = pages[j].crop(tuple(4*x for x in box2))
        maximum = max(hi for _,hi in ImageChops.difference(crop1,crop2).getextrema())
        assert maximum <= 2, maximum
        print(f"Tile {i+1}/{j+1} overlap: maximum RGB-channel difference {maximum}/255")

    for i,j in [(0,1),(2,3)]:
        check_pair(i,(188,36,198,262),j,(12,36,22,262))
    for i,j in [(0,2),(1,3)]:
        check_pair(i,(25,260,185,270),j,(25,28,185,38))
    print(f"{len(pages)} A4 pages at 101.6 dpi; all four 50 mm gauges span 200 px within 1 px")
