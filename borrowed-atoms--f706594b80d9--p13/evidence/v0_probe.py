"""Reproduce the initial risk probe from the project root."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from syntax import problem, show
from unify import solve

for source in [
    "(a b)(b c)*X = a",
    "[a]X = [b]X",
    "[a]X = [b]Y\nY = a",
    "X = f(Y)\nY = (a b)*X",
    "[a][a]a = [b][c]c",
]:
    result = solve(problem(source))
    print("input", repr(source))
    print("bindings", {x: show(t) for x, t in result.substitution.items()},
          "fresh", sorted(result.fresh), "conflict", result.conflict)
    print("rules", [event["rule"] for event in result.trace])
