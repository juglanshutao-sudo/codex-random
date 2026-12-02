"""Verify authored enumeration, engine contracts and desktop/mobile gameplay."""
import json
import subprocess
import sys
from pathlib import Path

root=Path(__file__).resolve().parent
def run(*args,input=None):
    return subprocess.check_output(args,cwd=root,text=True,input=input)

observed=json.loads(run(sys.executable,'tools/probe.py'))
assert observed==json.loads((root/'evidence/v0.json').read_text()),'Independent oracle changed.'
print('V0 survey reproduced: 648 complete histories.')
engine=run('node','tools/engine-test.mjs',input=run(sys.executable,'tools/probe.py','--ballots'))
assert json.loads(engine)==json.loads((root/'evidence/v1-engine.json').read_text())
print(engine.strip())
branch=run('node','tools/branch-test.mjs',input=run(sys.executable,'tools/probe.py','--ballots'))
assert json.loads(branch)==json.loads((root/'evidence/v3-branches.json').read_text())
print(branch.strip())
browser=json.loads(run(sys.executable,'tools/playthrough.py'))
assert browser==json.loads((root/'evidence/v1-browser.json').read_text()),'Browser outcomes changed.'
print(f"{len(browser['runs'])} browser campaigns match the recorded ballots; no page errors.")
