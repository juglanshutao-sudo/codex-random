"""V0 experiment: retain row and bound for a conflict outside the origin component."""
import json
import sys
from dataclasses import asdict
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from temporal import arcs_for, feasible_or_cycle

network = json.loads((root / "examples/v0-cycle.json").read_text())
_, cycle = feasible_or_cycle(network["events"], arcs_for(network["constraints"]))
assert {edge.label for edge in cycle} == {"edit-proof", "proof-press", "press-cutoff"}
assert sum(edge.weight for edge in cycle) == -1
print(json.dumps([asdict(edge) for edge in cycle], indent=2))
