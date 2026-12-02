"""Exercise exact layer boundaries and the nearest 16-bit-scale outside samples."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    cases = [
        ("review", 10, [8,8,2,5], [0,0,4]),
        ("near-outside", 60000, [48000,48001,12000,11999], [1,1,2]),
    ]
    curve = tmp/"measured.csv"
    curve.write_text("thickness_mm,transmission\n1.2,0.8\n2.4,0.2\n")
    ok = True
    for name, maxval, pixels, expected in cases:
        src = tmp/(name+".pgm")
        src.write_text(f"P2\n2 2\n{maxval}\n"+" ".join(map(str,pixels))+"\n")
        for step in ("0","0.1","0.2"):
            out = tmp/f"{name}-{step}"
            subprocess.run([sys.executable,str(root/"src/litho.py"),str(src),str(curve),str(out),
                       "--width-mm","10","--encoding","linear","--z-step-mm",step],check=True,capture_output=True)
            r = json.loads((out/"report.json").read_text())
            counts = [r[k] for k in ("clipped_dark","clipped_bright","in_range")]
            print(f"{name:12} step={step:3} range={r['usable_linear_transmission']} counts={counts} expected={expected}")
            ok &= counts==expected
    # At a 0.5 mm pitch the first and last valid layers are 1.5 and 2.0.
    # The exact linear response at those boundaries is 0.65 and 0.40.
    src = tmp/"off-grid.pgm"
    src.write_text("P2\n2 2\n100\n65 66 40 39\n")
    out = tmp/"off-grid"
    subprocess.run([sys.executable,str(root/"src/litho.py"),str(src),str(curve),str(out),
                    "--width-mm","10","--encoding","linear","--z-step-mm","0.5"],check=True,capture_output=True)
    report = json.loads((out/"report.json").read_text())
    counts = [report[k] for k in ("clipped_dark","clipped_bright","in_range")]
    print(f"off-grid     step=0.5 range={report['usable_linear_transmission']} counts={counts} expected=[1, 1, 2]")
    ok &= counts == [1,1,2] and report["usable_linear_transmission"] == [0.4,0.65]
    sys.exit(0 if ok else 1)
