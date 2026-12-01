"""GDAL 独立读取带旋转和错切的 world file，检验手算的判据。"""
from pathlib import Path
import subprocess

image = Path(__file__).resolve().parents[1] / "examples/tilted.png"
checks = [
    ("首格中心", "0.5 0.5", (400000.0, 3800000.0)),
    ("左上外缘", "0 0", (399998.25, 3800000.5)),
    ("右下外缘", "24 16", (400078.25, 3799992.5)),
]
print(subprocess.check_output(["gdalinfo","--version"], text=True).strip())
for name, pixel, expected in checks:
    cmd = ["gdaltransform", str(image)]
    out = subprocess.check_output(cmd, input=pixel+"\n", text=True)
    actual = tuple(map(float, out.split()[:2]))
    print(name, pixel, actual, "expected", expected)
    assert actual == expected
