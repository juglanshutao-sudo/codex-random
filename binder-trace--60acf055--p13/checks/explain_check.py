"""Hand-derived substitutions at different depths, including open arguments."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from binder import record
from lesson import explain


def first(source, n=1):
    return "\n".join(explain(record(source, "outer", n)["frames"][0]))


root = Path(__file__).resolve().parents[1]
detail = first((root / "examples/cross-scope.lambda").read_text())
assert "λv3.v2 v3 v0   index λ.#1 #0 'v0   global free = {v0}" in detail
assert "root.B.B.L.B.B.L #1 → root.B.B.B.L λ.#2 #0 'v0   |   crossed 1 binder" in detail
assert "root.B.B.L.B.B.R.R #3 → root.B.B.B.R.R #2" in detail
two = first("λa.(λx.x (λy.x)) a")
assert "root.B.L.B.L #0 → root.B.L #0   |   crossed 0 binders" in two
assert "root.B.L.B.R.B #1 → root.B.R.B #1   |   crossed 1 binder" in two
assert two.count("replace   ") == 2
assert "discard   " in first("(λx.λx.x) ignored")
assert "replace   " not in first("(λx.λx.x) ignored")
assert "no substitution performed" in first("(λx.x) y", 0)
assert first("y", 0) == "no redex in this frame"
print("explanation checks passed: contextual names, copied open operand, index decrement, two depths, shadowed binder, pending and normal frames")
