"""Read user-editable kit/map CSVs and prepare evidence-backed mappings."""
from collections import defaultdict
import csv
import io
import unicodedata

COLUMNS = ("source", "target", "source_name", "target_name")


def rows(path, required, optional=()):
    with path.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src, strict=True)
        header = reader.fieldnames or []
        if (not set(required) <= set(header) or set(header) - set(required + optional)
                or len(set(header)) != len(header)):
            raise ValueError(f"{path.name}: required CSV columns {','.join(required)}, "
                             f"optional {','.join(optional) or '(none)'}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path.name} line {reader.line_num}: wrong column count")
            yield f"{path.name} line {reader.line_num}", row


def key_number(cell, column, where):
    value = cell.strip()
    if not value.isascii() or not value.isdecimal() or len(value) > 3 or int(value) > 127:
        raise ValueError(f"{where}: {column} must be a MIDI key 0–127")
    return int(value)


def mapping_csv(path, draft=False):
    mapping, names = {}, {}
    for where, row in rows(path, COLUMNS[:2], COLUMNS[2:]):
        key = key_number(row["source"], "source", where)
        if key in names:
            raise ValueError(f"{where}: duplicate source {key}")
        names[key] = {n: row[n] for n in COLUMNS[2:] if row.get(n)}
        if not row["target"].strip():
            if draft:
                continue
            raise ValueError(f"{where}: source {key} needs a target; edit the draft CSV")
        mapping[key] = key_number(row["target"], "target", where)
    return mapping, names


def kit_csv(path):
    if path is None:
        return {}
    kit = {}
    for where, row in rows(path, ("key", "name")):
        key = key_number(row["key"], "key", where)
        if key in kit or not row["name"].strip():
            raise ValueError(f"{where}: duplicate key or missing instrument name")
        kit[key] = row["name"].strip()
    return kit


def normal(name):
    return " ".join(unicodedata.normalize("NFKC", name).casefold().split())


def prepare(events, channel, source_kit, target_kit, reuse, target_specified):
    mapping, labels = reuse
    by_label = defaultdict(list)
    for key, label in sorted(target_kit.items()):
        by_label[normal(label)].append(key)
    seen = {}
    for event in events:
        if event.keyed and (event.status & 15) + 1 == channel:
            item = seen.setdefault(event.data[0], {"first_tick": event.tick, "attacks": 0, "pressures": 0})
            item["attacks"] += int(event.on)
            item["pressures"] += int(not event.note)
    if not seen:
        raise ValueError("selected track/channel contains no note or polyphonic pressure keys")
    sheet = io.StringIO(newline="")
    writer = csv.DictWriter(sheet, COLUMNS, lineterminator="\n")
    writer.writeheader()
    decisions = []
    for key, stats in sorted(seen.items()):
        old = labels.get(key, {})
        source = source_kit.get(key, old.get("source_name", ""))
        candidates = by_label.get(normal(source), [])
        target = None
        if key in mapping:
            proposed = mapping[key]
            if old.get("source_name") and normal(old["source_name"]) != normal(source):
                reason = "changed-source-name"
            elif target_specified and proposed not in target_kit:
                reason = "target-absent"
            elif (target_specified and old.get("target_name")
                  and normal(old["target_name"]) != normal(target_kit[proposed])):
                reason = "changed-target-name"
            else:
                target, reason = proposed, "reused"
        elif len(candidates) == 1:
            target, reason = candidates[0], "unique-name"
        else:
            reason = "ambiguous-name" if candidates else "unmatched"
        target_name = "" if target is None else target_kit.get(target, old.get("target_name", ""))
        writer.writerow({"source": key, "target": target, "source_name": source, "target_name": target_name})
        decision = dict(source=key, source_name=source, target=target, reason=reason, candidates=candidates, **stats)
        if key in mapping:
            decision["prior_target"] = mapping[key]
        decisions.append(decision)
    return sheet.getvalue().encode("utf-8"), decisions
