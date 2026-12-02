"""Exercise one-direction repeats and actual source line provenance through the CLI."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def cli(path, *args, ok=True):
    run = subprocess.run([sys.executable, str(ROOT / "loom_lift.py"), str(path), *map(str,args)],
                         capture_output=True, text=True)
    assert (run.returncode == 0) == ok, run.stderr
    return run


s = ROOT / "examples/point-sampler.wif"
info = json.loads(cli(s, "--trace", 1, 12).stdout)
lines = s.read_text().splitlines()
for ref in info["records"]:
    assert lines[ref["line"]-1] == f"{ref['key']}={ref['value']}"
assert info["front"] == "warp" and info["shaft"] == 2
assert "outside cloth" in cli(s, "--trace", 22, 1, ok=False).stderr
print("Trace P1/E12 resolves all four records to original lines; P22 outside bounds")
with tempfile.TemporaryDirectory() as directory:
    work = Path(directory)
    for mode, count in [("finite",0),("repeat-ends",0),("repeat-picks",1),("repeat",1)]:
        out = work / mode
        cli(ROOT / "examples/seam.wif", "--out", out, "--mode", mode, "--limit", 2)
        with (out / "floats.csv").open(newline="") as f:
            rows = [r for r in csv.DictReader(f) if r["face"] == "front" and r["yarn"] == "warp"]
        assert len(rows) == count
        print(mode, "seam-only front warp count", count)
    sparse = work / "sparse.wif"
    sparse.write_text("""[WIF]
Version=1.1
[WEAVING]
Shafts=3
Treadles=3
Rising Shed=false
[WARP]
Threads=3
[WEFT]
Threads=3
[THREADING]
1=1
2=2
3=3
[TIEUP]
1=1
2=2
[TREADLING]
1=1,2
3=3
[LIFTPLAN]
1=1,2
2=0
""")
    for pick, up in [(1,[3]),(2,[1,2,3]),(3,[1,2,3])]:
        probe = json.loads(cli(sparse, "--trace", pick, 1).stdout)
        assert probe["raised_shafts"] == up
        if pick in [2,3]:
            assert any(r["line"] is None for r in probe["records"])
    print("Sinking dual file: multi-pedal lowered union, empty pick and untied pedal correspond")
    out = work / "sparse"
    cli(sparse, "--out", out, "--mode", "repeat", "--limit", 4)
    with (out / "floats.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert any(r["yarn"] == "warp" and r["thread"] == "3" and r["length"] == "unbounded" for r in rows)
    print("Uninterlaced warp end 3: exported unbounded span")
    raw = sparse.read_text()
    direct = work / "direct.wif"
    direct.write_text(raw.split("[TIEUP]")[0]+"[LIFTPLAN]\n1=1,2\n2=0\n")
    assert json.loads(cli(direct,"--trace",1,3).stdout)["encoding"] == "liftplan"
    for name, bad, hint in [
        ("multi-thread",raw.replace("[THREADING]\n1=1","[THREADING]\n1=1,2"),"exactly one shaft"),
        ("duplicate",raw.replace("[TIEUP]","[THREADING]\n[TIEUP]"),"duplicate"),
        ("out-of-range",raw.replace("3=3\n[TIEUP]","3=4\n[TIEUP]"),"1..3"),
        ("invalid-shed",raw.replace("Shed=false","Shed=unclear"),"invalid boolean"),
        ("invalid-zero",raw.replace("1=1,2","1=0,1"),"1..3"),
        ("partial",raw.split("[TREADLING]")[0],"incomplete treadle encoding")]:
        source = work / (name+".wif")
        source.write_text(bad)
        assert hint in cli(source,"--out",work/(name+"-packet"),ok=False).stderr
    print("Direct-only file accepted; six invalid draft cases returned actionable errors")
