"""Compare each endpoint-derived removal with an independent, full-window daily count."""
from collections import Counter
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from overlap import overlap

BASE = date(2024, 2, 21).toordinal()
SEED = 271828


def calendar_day(index):
    return date.fromordinal(BASE + index).isoformat()


def consecutive(mask):
    begins = [i for i, yes in enumerate(mask) if yes and (i == 0 or not mask[i-1])]
    ends = [i for i, yes in enumerate(mask) if yes and (i == len(mask)-1 or not mask[i+1])]
    return list(zip(begins, ends))


def daily_fragments(ledger, roster, quorum, min_days):
    """Scan from scratch, independently counting known and possible missing stations each day."""
    known = [sum(day[s] == "-" for s in roster) for day in ledger]
    possible = [sum(day[s] != "+" for s in roster) for day in ledger]
    def boundary(day):
        if day < 0 or day >= len(ledger):
            return "window_edge"
        return "unknown_coverage" if possible[day] >= quorum else "observed_break"

    fragments = []
    for first, last in consecutive([count >= quorum for count in known]):
        left, right = boundary(first - 1), boundary(last + 1)
        fragments.append({
            "start": calendar_day(first), "end": calendar_day(last), "days": last-first+1,
            "left_boundary": left, "right_boundary": right,
            "duration_kind": "exact" if left == right == "observed_break" else "lower_bound",
            "reportable": last-first+1 >= min_days,
        })
    return fragments


def compare_ledgers(cases=640):
    rng = random.Random(SEED)
    outcomes, boundaries = Counter(), Counter()
    parents = 0
    digest = sha256()
    for case in range(cases):
        roster = [chr(65+i) for i in range(rng.randint(1, 7))]
        length = rng.randint(1, 25)
        quorum = rng.randint(1, min(5,len(roster)+1))
        duration = rng.randint(1, min(5,length))
        ledger = [{s:rng.choice("??+++-----") for s in roster} for _ in range(length)]
        coverage, gaps = {}, []
        for station in roster:
            coverage[station] = [(BASE+a, BASE+b) for a,b in consecutive([d[station] != "?" for d in ledger])]
            for a,b in consecutive([d[station] == "-" for d in ledger]):
                gaps.append({"station":station, "id":f"{station}.{a}", "a":BASE+a, "b":BASE+b})
        reports = []
        overlap("PRCP", (BASE, BASE+length-1), coverage, gaps, quorum, duration, sensitivity=reports)
        reference = [r for r in daily_fragments(ledger,roster,quorum,duration) if r["reportable"]]
        assert [(r["start"],r["end"]) for r in reports] == [(r["start"],r["end"]) for r in reference], case
        for report in reports:
            parents += 1
            assert [r["removed"] for r in report["station_removals"]] == roster
            for result in report["station_removals"]:
                retained = [s for s in roster if s != result["removed"]]
                all_fragments = daily_fragments(ledger,retained,quorum,duration)
                fragments = [f for f in all_fragments if report["start"] <= f["start"] <= report["end"]]
                assert fragments == result["fragments"], (case,report,result)
                kept = [f for f in fragments if f["reportable"]]
                days = sum(f["days"] for f in kept)
                assert (result["quorum_days"],result["reported_days"]) == (sum(f["days"] for f in fragments),days)
                if len(kept) >= 2:
                    expected = "split"
                elif not kept:
                    expected = "disappeared"
                elif kept[0]["start"] == report["start"] and kept[0]["end"] == report["end"]:
                    expected = "unchanged"
                else:
                    expected = "shortened"
                assert result["outcome"] == expected, (case,result)
                outcomes[expected] += 1
                for f in fragments:
                    boundaries.update((f["left_boundary"], f["right_boundary"]))
        digest.update(json.dumps([ledger,reports],sort_keys=True).encode())
    return {"seed": SEED, "ledgers": cases, "parent_events": parents, "station_removals":sum(outcomes.values()),
            "outcomes":dict(sorted(outcomes.items())), "fragment_boundaries":dict(sorted(boundaries.items())),
            "ledger_and_report_sha256":digest.hexdigest()}


if __name__ == "__main__":
    print(json.dumps(compare_ledgers(), indent=2))
