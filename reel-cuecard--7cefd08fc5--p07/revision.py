"""Compare two parsed playlists using scoped labels and unique source-frame witnesses."""
from collections import Counter, defaultdict
from fractions import Fraction


INCOMPLETE = {"marker-trim-unsupported", "marker-track-excluded", "marker-track-ambiguous", "marker-excluded"}


def grouped(card):
    groups = defaultdict(list)
    for reel in card["reels"]:
        for marker in reel["markers"]:
            groups[marker["scope"], marker["label"]].append({**marker, "reel_index": reel["index"], "picture_rate": reel["picture_rate"]})
    return groups


def source(row):
    return row["picture_id"], Fraction(row["picture_unit"]) / Fraction(row["picture_rate"])


def pair(old, new, reason):
    delta = Fraction(new["composition_seconds"]) - Fraction(old["composition_seconds"])
    changes = []
    if delta:
        changes.append("time")
    if source(old) != source(new):
        changes.append("source")
    if old["annotation"] != new["annotation"]:
        changes.append("annotation")
    if old["reel_id"] != new["reel_id"]:
        changes.append("reel")
    status = "moved" if delta else "changed" if changes else "unchanged"
    return dict(status=status, reason=reason, before=[old], after=[new], delta_seconds=str(delta), changes=changes)


def compare(old_card, new_card):
    old_groups, new_groups = grouped(old_card), grouped(new_card)
    old_incomplete, new_incomplete = (any(d["code"] in INCOMPLETE for d in c["diagnostics"])
                                      for c in (old_card, new_card))
    entries = []
    for scope, label in sorted(old_groups.keys() | new_groups.keys()):
        old, new = old_groups[scope, label], new_groups[scope, label]
        bucket = []
        if len(old) == len(new) == 1:
            bucket.append(pair(old[0], new[0], "unique scoped label"))
        else:
            old_counts = Counter(map(source, old))
            new_by_source = defaultdict(list)
            for row in new:
                new_by_source[source(row)].append(row)
            stable = {s for s in old_counts if old_counts[s] == 1 and len(new_by_source[s]) == 1}
            for row in old:
                if source(row) in stable:
                    bucket.append(pair(row, new_by_source[source(row)][0], "unique picture ID and source time"))
            before = [row for row in old if source(row) not in stable]
            after = [row for row in new if source(row) not in stable]
            if before and after:
                bucket.append(dict(status="ambiguous", reason="repeated label without a unique source match",
                                   before=before, after=after, delta_seconds=None, changes=[]))
            elif before or after:
                incomplete = new_incomplete if before else old_incomplete
                status = "unverified" if incomplete else ("removed" if before else "added")
                reason = ("opposite playlist contains excluded markers" if incomplete
                          else "scoped label occurrences on one side only")
                for row in before or after:
                    bucket.append(dict(status=status, reason=reason, before=[row] if before else [],
                                       after=[row] if after else [], delta_seconds=None, changes=[]))
        for item in bucket:
            entries.append({**item, "label": label, "scope": scope})
    def order(item):
        time = min(Fraction(r["composition_seconds"]) for r in item["after"] or item["before"])
        return (time, item["label"], item["scope"])
    def identity(card):
        return {k: card[k] for k in ("title", "cpl_id", "duration_seconds", "duration_time", "diagnostics")}
    return dict(previous=identity(old_card), revised=identity(new_card), show_start=new_card["show_start"],
                counts=dict(Counter(item["status"] for item in entries)), entries=sorted(entries, key=order))


def text_comparison(report):
    lines = ["CPL revision comparison", "Previous: " + report["previous"]["cpl_id"], "Revised: " + report["revised"]["cpl_id"]]
    for entry in report["entries"]:
        def where(rows):
            return ", ".join(f"R{r['reel_index']} {r['composition_time']} unit {r['picture_unit']}" for r in rows) or "—"
        delta = entry["delta_seconds"]
        lines.append(f"{entry['status']:10} {entry['label']} [{entry['scope']}]   {where(entry['before'])} → {where(entry['after'])}"
                     + (f"   shift {delta}s" if delta is not None else "") + f"   ({entry['reason']})")
    for side in ("previous", "revised"):
        for note in report[side]["diagnostics"]:
            lines.append(f"Check {side}, reel {note['reel'] or '—'}: {note['message']}")
    return "\n".join(lines)
