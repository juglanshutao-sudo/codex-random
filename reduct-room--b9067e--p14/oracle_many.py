"""Evaluate the shared 12-atom browser fixture with clingo and the public CLI."""
import json
import subprocess
from pathlib import Path

import clingo

root = Path(__file__).resolve().parent
fixture = root / "examples/six-pairs.lp"
ctl = clingo.Control(["0", "--warn=none"])
ctl.add("base", [], fixture.read_text())
ctl.ground([("base", [])])
with ctl.solve(yield_=True) as handle:
    expected = sorted(sorted(map(str, m.symbols(atoms=True))) for m in handle)
actual = json.loads(subprocess.check_output(["node", str(root / "cli.js"), "solve", str(fixture)]))
assert sorted(actual["models"]) == expected and len(expected) == 64 and actual["checked"] == 4096
print(json.dumps({"clingo":clingo.__version__,"models":expected}, indent=2))
