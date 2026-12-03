"""Re-run independent V1 review cases using the public command line."""
import json
from itertools import permutations, product
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from diagnostics import divergence, priority
from engine import Grammar, Index, candidates


def check(condition, label):
    if not condition:
        raise AssertionError(label)


def call(*args, status=0):
    result = subprocess.run([sys.executable, "-B", "axial.py", *map(str, args)], cwd=ROOT,
                            text=True, capture_output=True)
    check(result.returncode == status, (args, result.stdout, result.stderr))
    return result.stdout if status == 0 else result.stderr


def static_agreement():
    alphabet = (None, "A", "B")
    patterns = []
    for i, (left, right) in enumerate(product(alphabet, repeat=2)):
        rule = dict(id=f"r{i}", **{"from":"C"}, to="K")
        if left:
            rule["left"] = left
        if right:
            rule["right"] = right
        patterns.append(rule)
    total = 0
    for rules in permutations(patterns, 3):
        g = Grammar(dict(axiom="", rules=list(rules)))
        winners = set()
        for l, r in product(("", "A", "B", "U"), repeat=2):
            old = l + "C" + r
            idx = Index(old, g.ignore)
            first = next((rule["id"] for rule, failed in candidates(g, idx, len(l)) if not failed), None)
            winners.add(first)
        for row in priority(g):
            check((row["blocked_by"] is None) == (row["rule"] in winners), row)
            if row["witness"] is not None:
                idx = Index(row["witness"], g.ignore)
                actual = next(rule["id"] for rule, failed in candidates(g, idx, row["at"]) if not failed)
                check(actual == row["rule"], row)
            total += 1
    return total


def indel_agreement():
    words = ["".join(w) for n in range(6) for w in product("AB", repeat=n)]
    count = 0
    for short in words:
        for long in words:
            if len(short) >= len(long):
                continue
            length = len(long) - len(short)
            starts = [i for i in range(len(short)+1) if long[:i] + long[i+length:] == short]
            if not starts:
                continue
            for a, b in ((short,long),(long,short)):
                left, right, _, _ = divergence(a, b)
                check(starts == list(range(left, right+1)), (a,b,starts,left,right))
                count += 1
    return count


def main():
    for file, terms in (("priority", ["unreachable specific", "any  1"]),
                        ("priority-reversed", ["can win     specific", "can win     any", "any  0"])):
        result = call("lint", f"examples/{file}.json", "--steps",1)
        check(all(k in result for k in terms), result)
        print(result.rstrip())
    print("Constructive priority labels checked:", static_agreement())
    print("Pure insertion/deletion alignment checks:", indel_agreement())
    print(call("replay", "examples/damaged-replay.json", status=2).rstrip())
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"record.json"
        grammar = dict(axiom="ABCDE", rules=[
            {"id":"grow","from":"A","to":"XX"},
            {"id":"erase","from":"B","to":""},
            {"id":"copy","from":"C","to":"XX"}])
        # Expected XXXXDE. Shared seam after A includes the production that erased B.
        for name, actual, terms in (
            ("insert at erased seam", "XXQXXDE", ["offset 2","insertion-seam", "A@0 via grow", "B@1 via erase","C@2 via copy"]),
            ("drop repeated X", "XXXDE", ["offset 3","starts 0..3", "A@0 via grow", "C@2 via copy"]),
            ("append", "XXXXDEQ", ["offset 6","E@4 via identity"]),
            ("remove tail", "XXXXD", ["offset 5","E@4 via identity"]),
            ("replace expanded copies", "ZZZZDE", ["offset 0","A@0 via grow","C@2 via copy"]),
            ("insert repeated X", "XXXXXDE", ["offset 4","starts 0..4","B@1 via erase"]),
        ):
            path.write_text(json.dumps(dict(format="axial-replay/1", grammar=grammar, steps=1, words=["ABCDE",actual])))
            msg = call("replay", path, status=2)
            check(all(t in msg for t in terms), (name,msg))
            print(f"\n{name}\n{msg.rstrip()}")
        zero = dict(format="axial-replay/1", grammar=grammar, steps=0, words=[""])
        path.write_text(json.dumps(zero))
        check("supplied axiom" in call("replay", path, status=2), "axiom attribution")
        large = "A"*4096
        path.write_text(json.dumps(dict(format="axial-replay/1", grammar=dict(axiom=large,rules=[]),
                                        steps=1, words=[large, ""])))
        msg = call("replay", path, status=2)
        check(len(msg) < 900 and "4090 more source rows" in msg, msg)
    print("PASS V2 review counterexamples and bounded diagnostics")


if __name__ == "__main__":
    main()
