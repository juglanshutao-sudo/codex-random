"""Summarize the two recorded schedules through two clock sources."""
from pathlib import Path
from clockhar import analyze, compare, groups, ms

root = Path(__file__).resolve().parent / "examples" / "paired"
for label, suffix in (("Playwright HAR", ""), ("Performance Timeline", "-timeline")):
    sides = [analyze(groups(root / f"{name}{suffix}.har"), None, True) for name in ("sequential", "parallel")]
    d = compare(*sides)["candidate_minus_baseline"]
    assert all(side["used"] == 4 for side in sides)
    assert sum(d["span_components"].values()) == d["metrics"]["span"]
    print(label, "| sequential / parallel")
    for side in sides:
        print("  entries", side["used"], "peak", side["peak"], "span ms", ms(side["metrics"]["span"]))
    print("  change ms", {k:ms(v) for k,v in d["span_components"].items()}, "sum", ms(d["metrics"]["span"]))
    print("  both fully covered phases", [k for k,v in d["phase_coverage"].items() if v["complete"]])
