"""Two ten-frame pieces. Incoming starts on frame S with two leader frames.
Half speed for the first four ticks, full speed thereafter. No shutter latency.
Print every shown source id and count unique missing ids and projected blanks."""
import json

def probe(start, cut):
    truth = [f"{reel}{n}" for reel in "AB" for n in range(10)]
    seen = []
    for t in range(32):
        elapsed = max(0, t - start)
        pos = min(4, elapsed) // 2 + max(0, elapsed - 4) - 2
        if t >= cut and pos >= 10:
            break
        if t < cut:
            seen.append(f"A{t}" if t < 10 else None)
        else:
            seen.append(f"B{pos}" if pos >= 0 else None)
    return dict(start=start, cut=cut, actual=seen, blanks=seen.count(None),
                missing=[x for x in truth if x not in seen])
cases = {k: probe(s,c) for k,s,c in [
    ("ideal",6,10),("early",6,8),("late",6,12),("late_motor",8,10)]}
assert [(i["blanks"],len(i["missing"])) for i in cases.values()] == [(0,0),(2,2),(2,2),(2,0)]
print(json.dumps(cases,indent=2))
