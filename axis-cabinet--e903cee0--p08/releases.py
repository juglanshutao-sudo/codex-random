"""Compare supported normalization functions and explicit named locations across releases."""
from cabinet import display_name, ensure_mappable, map_axis


def critical_values(axis):
    lo, middle, hi = (axis[k] for k in ("minimum", "default", "maximum"))
    values = {lo, middle, hi}
    for source, _ in axis["points"]:
        width = (middle - lo) if source < 0 else (hi - middle)
        values.add(middle + source * width)
    return values


def curve_change(old, new):
    # Clamped mappings are constant outside their axis bounds. Within the
    # union of their knots their difference is linear on each open interval.
    knots = sorted(critical_values(old) | critical_values(new))
    witness = None
    largest = -1
    for design in knots:
        a = map_axis(old, design)["mapped"]
        b = map_axis(new, design)["mapped"]
        delta = abs(b-a)
        if delta > largest:
            largest = delta
            witness = dict(design=design, before=a, after=b)
    return dict(tag=old["tag"], bounds_before=[old[k] for k in ("minimum","default","maximum")],
                bounds_after=[new[k] for k in ("minimum","default","maximum")],
                knots_checked=len(knots), max_abs_drift=largest,
                witness=witness if largest else None)


def named_locations(report, tags, language):
    locations = {}
    for inst in report["instances"]:
        point = tuple(inst["coordinates"][tag] for tag in tags)
        name = display_name(report, inst["name_id"], language)
        locations.setdefault(point, []).append(name)
    for labels in locations.values():
        labels.sort()
    return locations


def compare(before, after, language="en"):
    for report in (before, after):
        ensure_mappable(report)
    a, b = ({axis["tag"]: axis for axis in r["axes"]} for r in (before, after))
    tags = sorted(a)
    common = sorted(a.keys() & b.keys())
    comparison = dict(added_axes=sorted(b.keys()-a.keys()), removed_axes=sorted(a.keys()-b.keys()),
                      curves=[curve_change(a[t],b[t]) for t in common],
                      compared_language=language, named_locations_comparable=a.keys()==b.keys(),
                      before_records=len(before["instances"]), after_records=len(after["instances"]))
    if not comparison["named_locations_comparable"]:
        return comparison
    previous, current = (named_locations(r, tags, language) for r in (before,after))
    counts = dict(removed=0, added=0, relabeled=0, unchanged=0)
    changes = []
    for point in sorted(previous.keys() | current.keys()):
        old, new = previous.get(point, []), current.get(point, [])
        if old == new:
            counts["unchanged"] += 1
            continue
        state = "added" if not old else "removed" if not new else "relabeled"
        counts[state] += 1
        changes.append(dict(state=state, coordinates=dict(zip(tags,point)), before=old, after=new))
    comparison.update(location_counts=counts, changed_locations=changes)
    return comparison
