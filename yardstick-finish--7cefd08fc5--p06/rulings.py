"""A replayable race officer decision references the complete disputed observation set."""
import hashlib
import json
import re
from collections import defaultdict
from datetime import datetime

FIELDS = ("record", "sail", "finish", "laps", "status")
EVENT_KEYS = {"sail", "source_id", "snapshot", "selected", "officer", "reason", "recorded_at"}


def snapshot(observations):
    return [{key: row[key] for key in FIELDS} for row in observations]


def source_id(records):
    data = json.dumps(records, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def validate(events):
    if not isinstance(events, list):
        raise ValueError("Rulings must be an ordered list.")
    by_sail = defaultdict(list)
    for num, event in enumerate(events, 1):
        fail = f"Ruling {num}: "
        if not isinstance(event, dict) or set(event) != EVENT_KEYS:
            raise ValueError(fail + "expected sail, source_id, snapshot, selected, officer, reason and recorded_at.")
        for key, limit in (("sail", 4096), ("officer", 120), ("reason", 600)):
            value = event[key]
            if not isinstance(value, str) or not value.strip() or len(value) > limit:
                raise ValueError(fail + f"{key} is required (maximum {limit} characters).")
        timestamp = event["recorded_at"]
        if not isinstance(timestamp, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,3})?Z", timestamp
        ):
            raise ValueError(fail + "recorded_at must give a UTC date and time.")
        try:
            datetime.fromisoformat(timestamp[:-1])
        except ValueError as exc:
            raise ValueError(fail + "invalid decision date.") from exc
        records = event["snapshot"]
        if not isinstance(records, list) or (event["selected"] is not None and len(records) < 2):
            raise ValueError(fail + "two or more disputed observations are required.")
        previous = 0
        for row in records:
            if (not isinstance(row, dict) or set(row) != set(FIELDS)
                or type(row["record"]) is not int or row["record"] <= previous
                or row["sail"] != event["sail"]
                or not all(isinstance(row[k], str) for k in FIELDS[1:])):
                raise ValueError(fail + "invalid observation snapshot.")
            previous = row["record"]
        if (not isinstance(event["source_id"], str) or not re.fullmatch("[0-9a-f]{64}", event["source_id"])
            or event["source_id"] != source_id(records)):
            raise ValueError(fail + "observation fingerprint mismatch.")
        selected = event["selected"]
        if selected is not None and (type(selected) is not int or selected not in {r["record"] for r in records}):
            raise ValueError(fail + "selected record must belong to this snapshot.")
        by_sail[event["sail"]].append(event)
    return by_sail


def apply(observations, events):
    records = snapshot(observations)
    fingerprint = source_id(records) if len(records) > 1 or events else ""
    if not events:
        return observations, fingerprint, "unresolved" if len(records) > 1 else ""
    last = events[-1]
    if last["selected"] is None:
        return observations, fingerprint, "withdrawn"
    if last["source_id"] != fingerprint:
        return [], fingerprint, "stale"
    return [o for o in observations if o["record"] == last["selected"]], fingerprint, "applied"
