"""Test the built package from outside the source directory.

Prepare with:
python3 -m pip install --no-deps --no-build-isolation --target tmp/install .
"""
import json
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--target",default="tmp/install")
parser.add_argument("--work",default="tmp/installed-smoke-work")
parser.add_argument("--out",default="evidence/installed-smoke.json")
args=parser.parse_args()
installed=ROOT/args.target; away=ROOT/args.work; away.mkdir(parents=True,exist_ok=True)
env=dict(os.environ); env["PYTHONPATH"]=str(installed)
commands=[]


def run(args,expect_json=False):
    argv=[sys.executable,*args]
    r=subprocess.run(argv,cwd=away,env=env,capture_output=True,text=True)
    commands.append({"argv":argv,"cwd":str(away),"exit":r.returncode,"stdout":r.stdout,"stderr":r.stderr})
    if r.returncode: raise RuntimeError(r.stderr)
    return json.loads(r.stdout) if expect_json else r.stdout.strip()


location=run(["-c","import plate_layout; print(plate_layout.__file__)"])
if not Path(location).resolve().is_relative_to(installed.resolve()): raise RuntimeError("Smoke test imported the source tree")
version=run(["-m","plate_layout","--version"])
run(["-m","plate_layout","template","--format","96","--out","spec.json","--force"])
run(["-m","plate_layout","plan","spec.json","--formats","csv","--candidates","2","--iterations","1000","--out","bundle","--force"])
report=run(["-m","plate_layout","validate","bundle/plan.json","--csv","bundle/wells.csv"],True)
if not report["valid"]: raise RuntimeError(report["errors"])
(ROOT/args.out).write_text(json.dumps({"version":version,"imported_module":location,"source_tree_imported":False,"installed_workflow_verified":report["valid"],"commands":commands},ensure_ascii=False,indent=2)+"\n")
print(f"Installed {version}: loaded {location}; template → plan → CSV validation passed outside source directory.")
