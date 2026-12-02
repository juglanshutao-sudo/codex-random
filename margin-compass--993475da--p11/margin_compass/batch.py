"""Prepare a scan queue once, then resume explicit, page-level decisions."""
import csv
import json
import math
import os
from pathlib import Path

from .estimate import MODEL, digest
from .workflow import export, inspect, new_folder, utc_now
from .research import dump

COLUMNS = ["id", "source_name", "status", "suggested_ccw_deg", "reasons", "preview",
           "action", "source_angle", "reviewer", "note"]


def read(path):
    return json.loads(path.read_text())


def prepare(sources, target, model=MODEL):
    target = Path(target).absolute()
    inputs = [Path(p).resolve() for p in sources]
    if not inputs or len(set(inputs)) != len(inputs):
        raise ValueError("Supply at least one source and list each path once")
    pages = []
    with new_folder(target) as folder:
        with (folder / "decisions.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=COLUMNS)
            writer.writeheader()
            for number, source in enumerate(inputs, 1):
                key = f"p{number:04d}"
                packet = {"id": key, "source": os.path.relpath(source, target), "name": source.name}
                row = {"id": key, "source_name": source.name}
                try:
                    review_dir = folder / "reviews" / key
                    r = inspect(source, review_dir, model)
                    packet.update(review_sha256=digest(review_dir / "review.json"),
                                  input_sha256=r["input_sha256"])
                    row.update(status=r["status"], suggested_ccw_deg=r["source_skew_ccw_deg"],
                               reasons=" | ".join(r["reasons"]), preview=f"reviews/{key}/preview.png")
                except (OSError, ValueError) as exc:
                    packet["intake_error"] = str(exc).replace(str(source), source.name)
                    row.update(status="intake_error", reasons=packet["intake_error"])
                writer.writerow(row)
                pages.append(packet)
        dump(folder / "batch.json", {"kind": "margin-compass-batch", "schema": 1,
                                     "created_utc": utc_now(), "pages": pages})
    return {"total": len(pages), "reviewable": sum("review_sha256" in p for p in pages),
            "decisions": str(target / "decisions.csv")}


def read_choices(path, keys):
    choices = {}
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        required = {"id", "action", "source_angle", "reviewer", "note"}
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError("Decision CSV needs id, action, source_angle, reviewer and note")
        for row in reader:
            key = row["id"]
            if key not in keys or key in choices:
                raise ValueError(f"Unknown or duplicate decision ID {key!r}")
            if None in row or any(row[k] is None for k in required):
                raise ValueError(f"Malformed decision row {key!r}")
            choices[key] = {k: row[k].strip() for k in required - {"id"}}
    return choices


def decision(row):
    action, angle = row["action"], row["source_angle"]
    if action not in ("accept", "override", "skip"):
        raise ValueError("Choose accept, override, skip, or leave action empty")
    if not row["reviewer"] or (action != "accept" and not row["note"]):
        raise ValueError("Supply a reviewer and a reason for overrides or skips")
    if (action == "override") != bool(angle):
        raise ValueError("Supply a source_angle only for an override")
    angle = float(angle) if angle else None
    if angle is not None and (not math.isfinite(angle) or abs(angle) > 45):
        raise ValueError("Source skew must be finite and within 45 degrees")
    return {"action": action, "source_angle": angle, "reviewer": row["reviewer"], "note": row["note"] or None}


def verify_prior(folder, review, packet, choice):
    if (folder / "skip.json").exists():
        old = read(folder / "skip.json")
        if (old["review_sha256"] != packet["review_sha256"] or old["decision"] != choice
                or old["input_sha256"] != packet["input_sha256"]
                or (folder / "corrected.png").exists() or (folder / "provenance.json").exists()):
            raise ValueError("Saved skip conflicts with current decision")
    else:
        old = read(folder / "provenance.json")
        angle = review["source_skew_ccw_deg"] if choice["action"] == "accept" else choice["source_angle"]
        actual = (old["decision"], old["reviewer"], old["note"], old["confirmed_source_skew_ccw_deg"])
        expected = ("accepted" if choice["action"] == "accept" else choice["action"],
                    choice["reviewer"], choice["note"], angle)
        if (actual != expected or old["review_sha256"] != packet["review_sha256"]
                or old["input_sha256"] != packet["input_sha256"]
                or digest(folder / "corrected.png") != old["output_sha256"]):
            raise ValueError("Saved export conflicts with decision or output hash")
    return "already_final"


def release_page(queue, target, packet, row):
    if "intake_error" in packet:
        raise ValueError("Intake failed: " + packet["intake_error"])
    if not row or not row["action"]:
        if target.exists():
            raise ValueError("A finalized page needs its original recorded decision")
        return "pending"
    choice = decision(row)
    review_dir = queue / "reviews" / packet["id"]
    review_path = review_dir / "review.json"
    if digest(review_path) != packet["review_sha256"]:
        raise ValueError("Review record changed since intake")
    review = read(review_path)
    if digest(review_dir / "preview.png") != review["preview_sha256"]:
        raise ValueError("Preview changed since intake")
    source = queue / packet["source"]
    if digest(source) != packet["input_sha256"]:
        raise ValueError("Input changed since intake; inspect the new source in a new queue")
    if target.exists():
        return verify_prior(target, review, packet, choice)
    if choice["action"] == "skip":
        with new_folder(target) as out:
            dump(out / "skip.json", {"input_sha256": packet["input_sha256"],
                                     "review_sha256": packet["review_sha256"],
                                     "decision": choice, "created_utc": utc_now()})
        return "skipped"
    export(source, review_path, target, choice["reviewer"], choice["source_angle"], choice["note"])
    return "exported"


def release(queue, target, csv_path=None):
    queue, target = Path(queue), Path(target)
    manifest = queue / "batch.json"
    batch = read(manifest)
    pages = batch["pages"]
    keys = [p["id"] for p in pages]
    if (batch["kind"] != "margin-compass-batch" or batch["schema"] != 1
            or keys != [f"p{n:04d}" for n in range(1, len(pages) + 1)]):
        raise ValueError("Unrecognized queue structure")
    choices = read_choices(Path(csv_path) if csv_path else queue / "decisions.csv", set(keys))
    owner = {"batch_sha256": digest(manifest)}
    if not target.exists():
        try:
            with new_folder(target) as out:
                dump(out / "batch-identity.json", owner)
        except (OSError, ValueError):
            if not (target / "batch-identity.json").is_file():
                raise
    if read(target / "batch-identity.json") != owner:
        raise ValueError("Release directory belongs to another queue")
    rows = []
    for p in pages:
        entry = {"id": p["id"], "name": p["name"]}
        try:
            entry["result"] = release_page(queue, target / p["id"], p, choices.get(p["id"]))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            entry.update(result="error", message=str(exc))
        rows.append(entry)
    return {"pages": rows, "errors": sum(r["result"] == "error" for r in rows),
            "pending": sum(r["result"] == "pending" for r in rows)}
