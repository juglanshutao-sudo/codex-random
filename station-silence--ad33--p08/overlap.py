"""Sweep half-open endpoints; all public dates are inclusive."""
from collections import defaultdict
from dataclasses import dataclass
from itertools import groupby

from ghcn_gap import span


@dataclass
class Atom:
    a: int
    b: int
    covered: tuple
    missing: tuple  # (station, gap_id) pairs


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


def bound_reason(neighbor, station_count, quorum):
    if neighbor is None:
        return "window_edge"
    possible = len(neighbor.missing) + station_count - len(neighbor.covered)
    if possible >= quorum:
        return "unknown_coverage"
    return "observed_break"


def overlap(element, window, coverage, gaps, quorum, min_days):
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
    return events,shortages
