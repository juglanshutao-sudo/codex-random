"""Sweep half-open endpoints; all public dates are inclusive."""
from collections import defaultdict
from dataclasses import dataclass
from functools import cached_property
from itertools import groupby

from ghcn_gap import span


@dataclass
class Atom:
    a: int
    b: int
    covered: tuple
    missing: tuple  # (station, gap_id) pairs

    @cached_property
    def missing_stations(self):
        return frozenset(station for station, _ in self.missing)

    @cached_property
    def covered_stations(self):
        return frozenset(self.covered)


def atoms_for(window, coverage, gaps):
    changes = defaultdict(list)
    for station, ranges in coverage.items():
        for a,b in ranges:
            changes[a].append(("covered",station,True))
            changes[b+1].append(("covered",station,False))
    for gap in gaps:
        changes[gap["a"]].append(("missing",gap["station"],gap["id"]))
        changes[gap["b"]+1].append(("missing",gap["station"],False))
    points = sorted({*changes, window[0], window[1]+1})
    active = {"covered":{}, "missing":{}}
    for a,stop in zip(points, points[1:]):
        for kind,station,value in changes[a]:
            if value:
                active[kind][station] = value
            else:
                del active[kind][station]
        yield Atom(a,stop-1,tuple(sorted(active["covered"])),tuple(sorted(active["missing"].items())))


def bound_reason(neighbor, station_count, quorum, removed=None):
    if neighbor is None:
        return "window_edge"
    possible = len(neighbor.missing) + station_count - len(neighbor.covered)
    if removed is not None and (removed in neighbor.missing_stations or removed not in neighbor.covered_stations):
        possible -= 1
    if possible >= quorum:
        return "unknown_coverage"
    return "observed_break"


def removal_result(atoms, first, last, station, station_count, quorum, min_days):
    """Remove one roster member while holding the window and both thresholds fixed."""
    def still_meets(index):
        atom = atoms[index]
        return len(atom.missing) - (station in atom.missing_stations) >= quorum

    fragments = []
    for meets, indices in groupby(range(first, last + 1), key=still_meets):
        if not meets:
            continue
        qualifying = list(indices)
        begin, end = qualifying[0], qualifying[-1]
        interval = span(atoms[begin].a, atoms[end].b)
        left = bound_reason(atoms[begin - 1] if begin else None, station_count, quorum, station)
        right = bound_reason(atoms[end + 1] if end + 1 < len(atoms) else None, station_count, quorum, station)
        fragments.append({
            **interval,
            "reportable": interval["days"] >= min_days,
            "left_boundary": left,
            "right_boundary": right,
            "duration_kind": "exact" if left == right == "observed_break" else "lower_bound",
        })
    reported = [fragment for fragment in fragments if fragment["reportable"]]
    retained_days = sum(fragment["days"] for fragment in reported)
    if not reported:
        outcome = "disappeared"
    elif len(reported) > 1:
        outcome = "split"
    elif retained_days == atoms[last].b - atoms[first].a + 1:
        outcome = "unchanged"
    else:
        outcome = "shortened"
    return {
        "removed": station,
        "outcome": outcome,
        "quorum_days": sum(fragment["days"] for fragment in fragments),
        "reported_days": retained_days,
        "fragments": fragments,
    }


def overlap(element, window, coverage, gaps, quorum, min_days, *, sensitivity=None):
    atoms = list(atoms_for(window, coverage, gaps))
    events, shortages = [], []
    for covered, grouped in groupby(atoms, key=lambda atom: atom.covered):
        same = list(grouped)
        if len(covered) < quorum:
            shortages.append({"element":element, **span(same[0].a,same[-1].b),
                              "covered_count":len(covered), "covered_stations":" ".join(covered)})
    groups = groupby(enumerate(atoms), key=lambda indexed: len(indexed[1].missing) >= quorum)
    for meets_threshold, grouped in groups:
        if not meets_threshold:
            continue
        group = list(grouped)
        first, start = group[0]
        last, end = group[-1]
        if end.b-start.a+1 < min_days:
            continue
        left = bound_reason(atoms[first-1] if first else None, len(coverage), quorum)
        right = bound_reason(atoms[last+1] if last+1 < len(atoms) else None, len(coverage), quorum)
        segments = []
        for missing,members in groupby((atom for _,atom in group), key=lambda atom:atom.missing):
            same = list(members)
            segments.append({**span(same[0].a,same[-1].b), "count":len(missing),
                             "members":[s for s,_ in missing], "gap_ids":[g for _,g in missing]})
        events.append({"element":element, **span(start.a,end.b),
                       "duration_kind":"lower_bound" if left != "observed_break" or right != "observed_break" else "exact",
                       "left_boundary":left, "right_boundary":right, "segments":segments})
        if sensitivity is not None:
            sensitivity.append({
                "element": element, **span(start.a, end.b),
                "min_stations": quorum, "min_days": min_days,
                "station_removals": [
                    removal_result(atoms, first, last, station, len(coverage), quorum, min_days)
                    for station in sorted(coverage)
                ],
            })
    return events,shortages
