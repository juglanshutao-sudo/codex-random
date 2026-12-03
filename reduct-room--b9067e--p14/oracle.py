"""Generate versioned external expectations. Product use does not require clingo."""
import json
import re
from pathlib import Path
import clingo

root = Path(__file__).parent
cases = json.loads((root / "examples/cases.json").read_text())
cases["dispatch"] = re.sub(r"^[A-Z][0-9]+: ", "", (root / "examples/dispatch.lp").read_text(), flags=re.M)
result = {}
for name, source in cases.items():
    control = clingo.Control(["0", "--warn=none"])
    control.add("base", [], source)
    control.ground([("base", [])])
    with control.solve(yield_=True) as handle:
        result[name] = sorted(sorted(str(atom) for atom in model.symbols(atoms=True)) for model in handle)
print(json.dumps({"clingo": clingo.__version__, "models": result}, indent=2))
