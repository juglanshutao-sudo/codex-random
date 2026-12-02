"""Optional. Test the actual recipient library against an analytic RGB oracle."""
import csv
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

import PyOpenColorIO as ocio

ROOT = Path(__file__).resolve().parents[1]
KNOWN = {
    "cabin/warm": [1.125, 1.01, .89, .012, -.004, -.021, .96, 1.01, 1.07, 1.08],
    "platform/cool": [.910, 1.03, 1.14, -.018, .005, .024, 1.04, .97, 1.02, .83],
    "Q/19-Dusk": [1.10, .90, 1.05, -.013, .021, .005, 1.07, .95, 1.03, .72],
}
SAMPLES = ((0., 0., 0.), (.18, .18, .18), (.12, .43, .81), (.9, .3, .15))


def expected_rgb(values, rgb):
    def clamp(value):
        return max(0., min(1., value))

    sop = [clamp(rgb[i] * values[i] + values[i + 3]) ** values[i + 6] for i in range(3)]
    luma = sum(v * w for v, w in zip(sop, (.2126, .7152, .0722)))
    return [clamp(luma + values[9] * (v - luma)) for v in sop]


print("OpenColorIO", ocio.__version__, flush=True)
with tempfile.TemporaryDirectory() as tmp:
    for kind, shots, ccc in (("default", "shots.csv", "night-train.ccc"), ("prefixed", "prefixed.csv", "prefixed.ccc")):
        parcel = Path(tmp) / kind
        table = ROOT / "examples" / shots
        subprocess.run([sys.executable, str(ROOT / "grade_parcel.py"), "pack",
                        str(table), str(ROOT / "examples" / ccc), str(parcel)], check=True)
        for row in csv.DictReader(table.read_text().splitlines()):
            cc = parcel / (row["shot"] + ".cc")
            correction = ocio.CDLTransform.CreateFromFile(str(cc), "")
            want = KNOWN[row["grade_id"]]
            got = [*correction.getSlope(), *correction.getOffset(), *correction.getPower(), correction.getSat()]
            assert correction.getID() == row["grade_id"]
            assert all(math.isclose(a, b, abs_tol=1e-12) for a, b in zip(want, got))
            file_transform = ocio.FileTransform(src=str(cc))
            file_transform.setCDLStyle(ocio.CDL_ASC)
            cpu = ocio.Config.CreateRaw().getProcessor(file_transform).getDefaultCPUProcessor()
            worst = max(abs(a - b) for rgb in SAMPLES
                        for a, b in zip(cpu.applyRGB(list(rgb)), expected_rgb(want, rgb)))
            assert worst < 1e-5, worst
            print(kind, cc.name, row["grade_id"], "ten values match; max RGB error", f"{worst:.8g}")
            if kind == "prefixed":
                root = ET.parse(cc).getroot()
                vendor = "{urn:production:camera}"
                assert root.get(vendor + "id") == "int-07"
                memo = root.find(vendor + "Memo")
                assert memo.get(vendor + "unit") == "A"
                assert memo.find(vendor + "Filter").text == "ND.6"
                assert memo.find("Free").text == "Rain"
