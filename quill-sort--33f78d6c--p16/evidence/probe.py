"""V0: does run-position tie breaking survive a second disk merge?"""
import heapq
import json
import tempfile
from contextlib import ExitStack
from pathlib import Path

rows = [(i % 3, i) for i in range(72, -1, -1)]
expected = sorted(rows, key=lambda row: row[0])
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    runs = []
    for i in range(0, len(rows), 5):
        path = root / f"start-{i}"
        path.write_text("".join(f"{a} {b}\n" for a, b in sorted(rows[i:i+5], key=lambda row: row[0])))
        runs.append(path)
    rounds = []
    while len(runs) > 1:
        rounds.append(len(runs))
        nxt = []
        for i in range(0, len(runs), 3):
            p = root / f"m{len(rounds)}-{i}"
            with ExitStack() as stack, p.open("w") as out:
                streams = [stack.enter_context(f.open()) for f in runs[i:i+3]]
                out.writelines(heapq.merge(*streams, key=lambda s: int(s.split()[0])))
            nxt.append(p)
        runs = nxt
    observed = [tuple(map(int, line.split())) for line in runs[0].read_text().splitlines()]
    assert observed == expected
    print(json.dumps(dict(rows=len(rows), distinct_keys=3, run_counts=rounds + [1], exact_stable_match=True)))
