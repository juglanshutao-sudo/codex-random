"""V0: three interaction patterns, independent token-stream rewrite."""
import itertools
import json


def derive(word, steps):
    seq = word.split()
    trace = [seq]
    for left, right, before, after in steps:
        seq = [right if x == left and before in (None, seq[i-1] if i else "#")
               and after in (None, seq[i+1] if i+1<len(seq) else "#") else x
               for i, x in enumerate(seq)]
        trace.append(seq)
    return [".".join(s) for s in trace]


cases = [
    ("feeding", ("e","i",None,"#"), ("k","ch",None,"i"), "k i", "k e"),
    ("bleeding", ("i","u",None,"#"), ("s","sh",None,"i"), "s i r a", "s i"),
    ("commuting", ("m","n",None,"#"), ("t","ts","#",None), "r a m", "t a m")]
report = []
for name, a, b, control, probe in cases:
    traces = {word: [derive(word, order) for order in itertools.permutations((a,b))]
              for word in (control,probe)}
    assert len({r[-1] for r in traces[control]}) == 1
    assert len({r[-1] for r in traces[probe]}) == (1 if name == "commuting" else 2)
    report.append({"type": name, "traces": traces})
print(json.dumps(report, ensure_ascii=False, indent=2))
