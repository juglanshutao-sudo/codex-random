"""Re-run the CLI and compare checked-in artefacts. Standard library only."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")


def cli(*args, data=None):
    return subprocess.run([sys.executable, "turtle_stack.py", *args], cwd=ROOT,
                          input=data, capture_output=True, env=ENV, check=True).stdout


def matches(actual, path):
    if actual != (ROOT/path).read_bytes():
        raise SystemExit(f"mismatch: {path}")
    print(hashlib.sha256(actual).hexdigest()[:16], path)


if __name__ == "__main__":
    subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-v"],
                   cwd=ROOT, env=ENV, check=True)
    for name in ("order", "iris"):
        program = f"examples/{name}.tstk"
        trace = cli("run",program,"--format","trace")
        matches(trace, f"examples/{name}.trace.json")
        restored = cli("replay","-",data=trace)
        assert restored == cli("run",program)
        print(name, "replay equals direct SVG")
    matches(restored, "examples/iris.svg")
    print("SVG paths", len(ET.fromstring(restored)))
    matches(cli("run", "examples/order.tstk","--format","paths"), "examples/order.paths.json")
    matches(cli("replay","examples/order.trace.json","--format","steps"), "evidence/order.steps")
    matches(cli("explain","examples/order.trace.json","--step","7","--point","10","10"), "evidence/order.probe.json")
    inverse_trace = cli("run", "examples/inverse.tstk","--format","trace")
    matches(inverse_trace, "examples/inverse.trace.json")
    for step, xy, preimage in [(7,["-5","9"],"point"), (14,["-5","11"],"line"),
                               (14,["-5","10"],"empty"), (17,["-5","9"],"point")]:
        probe = json.loads(cli("explain","-","--step",str(step),"--device-point",*xy,data=inverse_trace))
        assert probe["device_probe"]["preimage"] == preimage
        print("inverse step",step,probe["device_probe"])
    arch = cli("run","examples/arch.tstk","--format","trace")
    matches(cli("replay","-","--format","bounds",data=arch),"examples/arch.bounds.json")
    assert json.loads(cli("replay","-","--step","4","--format","bounds",data=arch))["geometry_box"] is None
    doc = json.loads((ROOT/"examples/iris.trace.json").read_bytes())
    print("iris expanded steps", len(doc["events"]), "max symbol depth", max(len(e["calls"]) for e in doc["events"]))
