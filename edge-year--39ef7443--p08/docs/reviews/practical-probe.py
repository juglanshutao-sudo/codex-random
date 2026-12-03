"""Run an independently chosen regional glyph collision through the CLI."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as temp:
    p = Path(temp)/"regions.json"
    data = json.loads((root/"examples/hoogerhyde.json").read_text())
    def run(doc):
        p.write_text(json.dumps(doc))
        out=subprocess.run([sys.executable,str(root/"edge_year.py"),str(p),"--json"],capture_output=True,text=True)
        assert out.returncode == 0,out.stderr
        return json.loads(out.stdout)["results"][0]
    x=run(data)
    print("Hoogerhyde catalogue circle",x["status"],x["years"])
    assert x["years"]==[1936,1956,1976]
    for origin,mark in (("US","++"),("US","OOO"),("DE","OSO"),("US","OSO"),(None,"OSO"),("FR","HSH")):
        data["observations"][0].update(origin=origin,mark=mark,evidence=[],source="synthetic glyph transcribed from Kodak TI-2660 p.2")
        x=run(data)
        print("physical origin",origin,"glyph",mark,"status",x["status"],"candidate years",x["years"])
