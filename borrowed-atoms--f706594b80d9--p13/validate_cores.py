"""Exhaustively enumerate subsets for the independent batch probe and edge cases."""
from itertools import combinations
import json
from pathlib import Path

from check import all_variables, failed_goals
from core import decode_witness, make_core, verify_core
from syntax import problem
from unify import solve


ROOT = Path(__file__).resolve().parent


# Four complete source texts from the batch's external core_probe.py.
CASES = [
    ("transport", "a # X\nX = (a b)*Y\nY = b\nZ = m\n[c]C = [a]a", [[1, 2, 3]]),
    ("occurs", "X = pair(Y,Y)\nY = box(Z)\nW = leaf()\nZ = X", [[1, 2, 4]]),
    ("capture", "[a]X = [b]Y\nY = pair(a,Z)\nZ = c\nW = e", [[1, 2]]),
    ("independent", "X = a\nX = b\nY = c\nY = d\nY = e", [[1, 2], [3, 4], [3, 5], [4, 5]]),
    ("unequal-sizes", (ROOT / "examples/cores/two-conflicts.nom").read_text(), [[2, 3], [5, 6, 7]]),
    ("duplicate-lines", "a # X\na # X\nX = a", [[1, 3], [2, 3]]),
    ("late-singleton", "X = a\nb # b", [[2]]),
    ("empty", "// no constraints", []),
    ("consistent", "[a]X = [b]b\na # [a]X", []),
]


def compare(label, text, expected):
    goals = problem(text)
    # Independent algorithm: classify every subset before checking its proper
    # one-line deletions. The oracle shares the nominal decision procedure.
    satisfiable = {}
    for n in range(len(goals) + 1):
        for chosen in combinations(goals, n):
            satisfied = solve(list(chosen)).conflict is None
            lines = tuple(int(g.source[1:]) for g in chosen)
            satisfiable[lines] = satisfied
    minimal = [list(lines) for lines, sat in satisfiable.items()
               if not sat and all(satisfiable[tuple(i for i in lines if i != n)] for n in lines)]
    assert minimal == expected, (label, minimal, expected)
    actual = make_core(goals, text)
    good, message = verify_core(goals, text, actual)
    assert good, message
    members = actual.get("members", [])
    returned = [m["line"] for m in members]
    assert returned in minimal if minimal else actual["status"] == "satisfiable"
    by_line = {int(g.source[1:]): g for g in goals}
    selected = [by_line[i] for i in returned]
    observations = []
    for member in members:
        env = decode_witness(member["witness_if_deleted"], all_variables(selected))
        # Test every original core row, including the omitted one.
        failures = [g["source"] for g in failed_goals(selected, env)]
        assert failures == ["L" + str(member["line"])]
        observations.append(dict(deletion=member["line"], witness=member["witness_if_deleted"],
                                 rejected_lines=failures))
    return dict(case=label, input=text, subsets=len(satisfiable),
                exhaustive_cores=minimal, returned=returned, replay=message,
                ground_checks=observations)


if __name__ == "__main__":
    scans = [compare(*x) for x in CASES]
    print(json.dumps(dict(cases=scans, subsets=sum(x["subsets"] for x in scans),
                          witnesses=sum(len(x["ground_checks"]) for x in scans)), indent=2))
