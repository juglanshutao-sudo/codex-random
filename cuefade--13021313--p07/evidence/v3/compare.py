"""Run an operator's rehearsal via the CLI and compare with shared cue timing."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[2]


def cli(*args):
    return subprocess.check_output([sys.executable, "-B", root / "cuefade.py", *args], text=True)


with TemporaryDirectory() as folder:
    work = Path(folder)
    source = root / "examples/departure.json"
    shared = json.loads(source.read_text())
    del shared["cues"][0]["timing"]
    baseline = work / "shared.json"
    baseline.write_text(json.dumps(shared))
    for show, name in ((baseline, "shared"), (source, "discrete")):
        out = work / name
        print(name, cli("compile", show, out).strip())
        with (out / "frames.csv").open() as fd:
            actual = list(csv.reader(fd))[1:]
        wrong = 0
        for row in actual:
            t, _, blue, _ = map(int, row)
            expected = max(0, t - 3000) * 240 // 4000
            wrong += blue != expected
        report = json.loads(cli("replay", out / "frames.csv", "5000"))
        print(f"blue at 5000 ms: {report['U1.042 sky.blue']}; off-target color samples: {wrong}/{len(actual)}")
        assert (wrong, report["U1.042 sky.blue"]) == ((13, 240) if name == "shared" else (0, 120))
    ferry = work / "ferry"
    cli("compile", root / "examples/last-ferry.json", ferry)
    for path in ferry.iterdir():
        assert path.read_bytes() == (root / "evidence/v1/ferry" / path.name).read_bytes()
    print("original ferry replay, trace and calls match V1 exports byte-for-byte")
