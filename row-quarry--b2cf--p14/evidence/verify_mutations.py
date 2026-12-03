"""Replay the reviewer cases separately against real copies of the published export."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MUTATIONS = ("entry", "rhythm", "candidate", "unselected_candidate", "missing_search", "section_start")


def run(name):
    with tempfile.TemporaryDirectory() as temp:
        take = Path(temp)/"take"
        shutil.copytree(ROOT/"examples/faultline",take)
        if name == "missing_search":
            (take/"search.json").unlink()
        else:
            filename = {"entry":"recipe", "rhythm":"recipe", "candidate":"score",
                        "unselected_candidate":"search","section_start":"score"}[name]
            path = take/(filename+".json")
            data = json.loads(path.read_text())
            if name == "entry":
                data["sections"][0]["entry"] = 16
            elif name == "rhythm":
                data["sections"][0]["rhythm"] = [8]
            elif name == "candidate":
                data["candidate"] = 2
            elif name == "unselected_candidate":
                data["candidates"][0]["intervals"][0] = 0
            else:
                data["sections"][1]["start_tick"] += 1
            path.write_text(json.dumps(data))
        checked = subprocess.run([sys.executable,"-B",str(ROOT/"quarry.py"),"verify",str(take)],
                                 capture_output=True,text=True)
        return dict(case=name,exit=checked.returncode,
                    detail=checked.stderr.strip().replace(str(take),"<take>") or "accepted")


if __name__ == "__main__":
    print(json.dumps([run(name) for name in MUTATIONS],indent=2))
