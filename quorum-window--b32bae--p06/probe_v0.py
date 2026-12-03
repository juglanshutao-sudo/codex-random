"""Repeat the first endpoint experiment, without involving an ICS parser."""
import json
from timeline import Fact, epoch, timeline, evaluate

base = epoch("2026-12-03T09:00:00Z")
facts = [Fact(p, "covered", p+"#cover", base, base+7200) for p in ["A", "B"]]
facts.extend([Fact("A", "busy", "A#1", base+900, base+2400),
              Fact("B", "tentative", "B#1", base+2400, base+3900)])
rows = timeline(base, base+7200, ["A", "B"], facts)
for policy, expected in [("strict", "10:05:00"), ("lenient", "09:40:00")]:
    result = evaluate(rows, 2400, policy)
    ranges = [w["start_range_inclusive"] for w in result["windows"] if w["start_range_inclusive"]]
    assert ranges[0][0] == "2026-12-03T"+expected+"Z"
    print(json.dumps({"policy": policy, "start_ranges_utc": ranges, "blocked_seconds": result["blocked_seconds"]}))
