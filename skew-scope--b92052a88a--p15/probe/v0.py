"""One-PE arrival experiment, independent of the grid implementation."""
import json

a = [2, 2, 0]
b = [3, 3, 3]
runs = []
for delay in [0, 1]:
    trace = []
    total = 0
    for tick in range(-1, 5):
        ka, kb = tick - delay, tick
        ka = ka if 0 <= ka < len(a) else None
        kb = kb if 0 <= kb < len(b) else None
        if ka is not None and kb is not None:
            total += a[ka] * b[kb]
        trace.append(dict(t=tick, ka=ka, kb=kb, tag_fault=ka != kb, acc=total))
    runs.append(dict(delay=delay, trace=trace, result=total, reference=sum(x*y for x,y in zip(a,b))))
assert runs[0]["result"] == runs[1]["result"] == 12
assert [r["t"] for r in runs[1]["trace"] if r["tag_fault"]] == [0,1,2,3]
assert not any(r["tag_fault"] for r in runs[0]["trace"])
print(json.dumps(runs, indent=2))
