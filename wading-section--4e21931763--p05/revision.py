"""Attribute two reductions of the same measurement to field edits and redistribution."""
import json
import math

POINTS = ("v02", "v06", "v08", "vmean")
INPUT_FIELDS = ("position", "depth", "method", *POINTS, "note", "bank")
FACTORS = ("width_effect", "depth_effect", "velocity_effect", "membership_effect")


def different(a, b):
    # Equivalent SI / US re-entry can differ by a few binary rounding steps.
    if isinstance(a, float) and isinstance(b, float):
        return not math.isclose(a, b, rel_tol=1e-15, abs_tol=0)
    return a != b


def physical_order(rows):
    return rows if rows[0]["bank"] == "left" else list(reversed(rows))


def adjacency(rows):
    result = {}
    for i, row in enumerate(rows):
        neighbors = []
        if i:
            neighbors.append(rows[i-1])
        if i+1 < len(rows):
            neighbors.append(rows[i+1])
        result[row["station"]] = {s["station"]:s["position"] for s in neighbors}
    return result


def encode(items):
    return json.dumps(items, ensure_ascii=False, separators=(",",":"))


def compare(base, current, old_summary, new_summary):
    old_order, new_order = physical_order(base), physical_order(current)
    old = {r["station"]:r for r in old_order}
    new = {r["station"]:r for r in new_order}
    shared = old.keys() & new.keys()
    if not shared or [k for k in old if k in shared] != [k for k in new if k in shared]:
        raise ValueError("cannot pair: shared station IDs must occur in the same physical left-to-right order")
    for k in shared:
        if old[k]["bank"] and new[k]["bank"] and old[k]["bank"] != new[k]["bank"]:
            raise ValueError(f"cannot pair: station {k!r} changed bank sides; check start_bank and station IDs")
    old_adj, new_adj = adjacency(old_order), adjacency(new_order)
    changes = []
    for k in dict.fromkeys([*new, *old]):
        a, b = old.get(k), new.get(k)
        fields = []
        near_a, near_b = old_adj.get(k, {}), new_adj.get(k, {})
        altered_neighbors = [name for name in dict.fromkeys([*near_a,*near_b])
                             if different(near_a.get(name),near_b.get(name))]
        dq = (b["flow"] if b else 0) - (a["flow"] if a else 0)
        dw = dd = dv = dm = 0
        if a is None or b is None:
            kind = "added" if b else "removed"
            dm = dq
        else:
            fields = [f for f in INPUT_FIELDS if different(a[f], b[f])]
            geom = any(different(a[f], b[f]) for f in ("lower","upper","width"))
            kind = "input" if fields else "redistributed" if geom or altered_neighbors else "unchanged"
            # Exact telescoping product differences in the documented order.
            dw = (b["width"] - a["width"]) * a["depth"] * a["velocity"]
            dd = b["width"] * (b["depth"] - a["depth"]) * a["velocity"]
            dv = b["width"] * b["depth"] * (b["velocity"] - a["velocity"])
        row = dict(station=k, kind=kind, changed_inputs=encode(fields),
                   changed_neighbors=encode(altered_neighbors))
        for name, s in (("before",a),("after",b)):
            for field in ("source_line","bank","position","lower","upper","width","depth","method",
                          *POINTS,"velocity","area","flow","note"):
                row[f"{field}_{name}"] = s[field] if s else ""
        row.update(flow_delta=dq,width_effect=dw,depth_effect=dd,velocity_effect=dv,membership_effect=dm)
        if not all(math.isfinite(row[key]) for key in ("flow_delta", *FACTORS)):
            raise ValueError("comparison exceeds finite numeric range")
        changes.append(row)
    effects = {f:math.fsum(s[f] for s in changes) for f in FACTORS}
    net_delta = new_summary["net_flow"] - old_summary["net_flow"]
    ledger_sum = math.fsum(s["flow_delta"] for s in changes)
    return changes, dict(before=old_summary["net_flow"],after=new_summary["net_flow"],net_delta=net_delta,
                         station_delta_sum=ledger_sum,effects=effects,
                         closure=net_delta-math.fsum(effects.values()),
                         counts={kind:sum(s["kind"]==kind for s in changes)
                                 for kind in ("input","redistributed","added","removed","unchanged")})


def correction_note(meta, report, changes):
    """Write the short handoff alongside the full, machine-readable ledger."""
    unit = report["flow_unit"]
    def display(value, signed=False):
        return format(value, ("+" if signed else "")+".12g") if value else "0"
    def show_side(value):
        return display(value) if value != "" else "absent"

    lines = [f"{meta['site']}  |  {meta['measurement']}  |  {meta['date']}",
             f"Current minus baseline ({unit})",
             f"{display(report['before'])} -> {display(report['after'])}  "
             f"({display(report['net_delta'],True)})", "",
             f"Verticals with edits or changed boundaries ({unit}):"]
    if report["baseline_measurement"].get("revision_label"):
        lines.insert(1,"Baseline: " + report["baseline_measurement"]["revision_label"])
    if meta.get("revision_label"):
        lines.insert(1,"Current: " + meta["revision_label"])
    for row in changes:
        if row["kind"] == "unchanged":
            continue
        tag = json.dumps(row["station"], ensure_ascii=False)
        lines.append(f"{tag}  {row['kind']}  {show_side(row['flow_before'])} -> "
                     f"{show_side(row['flow_after'])}  delta {display(row['flow_delta'],True)}")
        reasons = [f"CSV line {row['source_line_before'] or '—'} -> {row['source_line_after'] or '—'}"]
        if row["changed_inputs"] != "[]":
            reasons.append("edited " + row["changed_inputs"])
        if row["changed_neighbors"] != "[]":
            reasons.append("neighbor change " + row["changed_neighbors"])
        lines.append("  " + " | ".join(reasons))
        terms = [key + " " + display(row[key],True) for key in FACTORS if row[key]]
        if terms:
            lines.append("  " + " | ".join(terms))
    if report["counts"]["unchanged"] == len(changes):
        lines.append("No station input or boundary edits.")
    lines.extend(["",f"Unchanged station pairs: {report['counts']['unchanged']}",
                  f"Sum of station changes: {display(report['station_delta_sum'],True)} {unit}",
                  f"Net difference minus sum of effects: {display(report['closure'],True)} {unit}",
                  "Full before/after readings and source lines: changes.csv",
                  "Units and both input-file hashes: summary.json"])
    return "\n".join(lines)+"\n"
