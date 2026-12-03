"""Replay the reviewer's two CLI failures and valid controls. Run in project root."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

MODEL = '{"horizon":0,"initial":{"p":5},"rules":{"r":{"op":"set"}},"roots":[{"id":"x","t":0,"to":"p","kind":"r","value":9}]}'

def run(label, args):
    p = subprocess.run([sys.executable, "-B", "simulate.py", *args, "--json"], capture_output=True, text=True)
    if p.stdout:
        report = json.loads(p.stdout)
        print(label, p.returncode, report["match"], report["optimistic"]["state"],
              [r["bound"] for r in report["trace"] if r["action"] == "gvt"])
    else:
        print(label, p.returncode, p.stderr.strip())


if __name__ == "__main__":
    with TemporaryDirectory(dir=".") as folder:
        model = Path(folder) / "model.json"
        schedule = Path(folder) / "schedule.json"
        for key, modified in [
            ("op", MODEL.replace('"op":"set"', '"op":"set","op":"add"')),
            ("r", MODEL.replace('"r":{"op":"set"}', '"r":{"op":"add"},"r":{"op":"set"}')),
            ("p", MODEL.replace('"p":5', '"p":0,"p":5')),
            ("valid", MODEL),
        ]:
            model.write_text(modified)
            run(key, [model])
        for label, commands in [
            ("third", [["deliver","+x"],["run","p"],["deliver","+x"]]),
            ("first", [["deliver","-x"]]),
            ("budget-script", [["deliver","+x"],["run","p"]]),
        ]:
            schedule.write_text(json.dumps(commands))
            args = [model, "--schedule", schedule]
            run(label, args + (["--limit","1"] if label == "budget-script" else []))
        run("budget-drain", [model, "--limit", "1"])
        run("anti-first", ["examples/settlement.json", "--schedule", "examples/anti-first.json"])
