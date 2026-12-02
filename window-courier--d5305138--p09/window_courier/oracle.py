"""Independent byte/output oracle. Imports neither protocol nor simulator."""
import base64
import binascii
import hashlib
import json
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def first_mismatch(expected, actual):
    for offset, (left, right) in enumerate(zip(expected, actual)):
        if left != right:
            return offset
    return min(len(expected), len(actual)) if len(expected) != len(actual) else None


def check(source, recovered, events, stats):
    errors = []
    if not isinstance(events, list):
        raise ValueError("event stream must be an array")
    if not isinstance(stats, dict):
        errors.append("statistics must be an object")
        stats = {}
    stream = bytearray()
    delivery_count = close_count = sender_close_count = 0
    last_tick = -1
    for expected_id, row in enumerate(events):
        if not isinstance(row, dict):
            errors.append(f"event {expected_id} is not an object")
            continue
        if type(row.get("id")) is not int or row["id"] != expected_id:
            errors.append(f"event id sequence differs at {expected_id}")
        tick = row.get("at")
        if type(tick) is not int or tick < last_tick:
            errors.append(f"event time is invalid or decreases at {expected_id}")
        else:
            last_tick = tick
        if row.get("event") == "deliver":
            if close_count:
                errors.append(f"data delivered after receiver FIN at event {expected_id}")
            if row.get("offset") != len(stream):
                errors.append(f"non-contiguous delivery offset at event {expected_id}")
            try:
                value = row.get("payload_b64")
                if not isinstance(value, str):
                    raise ValueError("payload is not text")
                payload = base64.b64decode(value, validate=True)
            except (ValueError, binascii.Error) as exc:
                errors.append(f"invalid delivery payload at event {expected_id}: {exc}")
                continue
            if not payload or row.get("payload_bytes") != len(payload):
                errors.append(f"delivery payload length differs at event {expected_id}")
            stream.extend(payload)
            delivery_count += 1
        elif row.get("event") == "receiver_complete":
            close_count += 1
            if row.get("bytes") != len(stream):
                errors.append("receiver FIN byte count differs from delivery stream")
        elif row.get("event") == "sender_complete":
            sender_close_count += 1
    equal = source == recovered
    trace_equal = source == bytes(stream)
    if not equal:
        errors.append(f"recovered bytes differ from original at offset {first_mismatch(source, recovered)}")
    if not trace_equal:
        errors.append(f"delivery stream differs from original at offset {first_mismatch(source, stream)}")
    if bytes(stream) != recovered:
        errors.append("recovered file differs from independently reconstructed event stream")
    if close_count != 1 or sender_close_count != 1:
        errors.append(f"closure requires exactly one receiver FIN and sender completion; found {close_count}/{sender_close_count}")
    if stats.get("termination") != "drained" or stats.get("protocol_complete") is not True:
        errors.append("simulation did not complete and drain its channel")
    if not events or not isinstance(events[-1], dict) or events[-1].get("event") != "finish":
        errors.append("event stream has no final finish event")
    if stats.get("input_bytes") != len(source) or stats.get("recovered_bytes") != len(recovered):
        errors.append("summary byte counts differ from independently read files")
    return {"ok": not errors, "bytes_equal": equal, "trace_bytes_equal": trace_equal,
            "source_bytes": len(source), "recovered_bytes": len(recovered),
            "delivery_event_count": delivery_count, "source_sha256": digest(source),
            "recovered_sha256": digest(recovered),
            "first_mismatch": first_mismatch(source, recovered), "errors": errors}


def verify_directory(directory, external_source=None):
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError("manifest must be an object")
    source = Path(external_source).read_bytes() if external_source else (directory / "input.bin").read_bytes()
    recovered = (directory / "recovered.bin").read_bytes()
    events = [json.loads(line) for line in (directory / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    report = check(source, recovered, events, manifest.get("stats", {}))
    required = {"input.bin", "recovered.bin", "events.jsonl", "decisions.json"}
    files = manifest.get("files", {})
    if not isinstance(files, dict):
        raise ValueError("manifest files must be an object")
    if manifest.get("schema") != "window-courier-run-v1" or set(files) != required:
        report["errors"].append("manifest schema or file inventory is invalid")
    for name in sorted(required):
        if digest((directory / name).read_bytes()) != files.get(name):
            report["errors"].append(f"artifact checksum mismatch: {name}")
    if external_source and source != (directory / "input.bin").read_bytes():
        report["errors"].append("archived input differs from the supplied independent source")
    report["ok"] = not report["errors"]
    return report
