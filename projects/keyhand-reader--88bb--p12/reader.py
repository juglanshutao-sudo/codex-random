"""Train, inspect, correct and compare saved personal Morse timing models."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import statistics
import sys
import tempfile

import keyhand as kh


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def vocabulary(path):
    return [w.strip() for w in Path(path).read_text(encoding="utf-8").splitlines() if w.strip()]


def emit(value, path):
    payload = json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if path is None:
        sys.stdout.write(payload)
        return
    # Publish only complete data, and never overwrite another process's output.
    with tempfile.NamedTemporaryFile(mode="w", dir=Path(path).parent, delete=False,
                                     encoding="utf-8") as tmp:
        try:
            tmp.write(payload)
            tmp.flush()
            os.fsync(tmp.fileno())
        except BaseException:
            os.unlink(tmp.name)
            raise
    try:
        os.link(tmp.name, path)
    finally:
        os.unlink(tmp.name)


def import_edges(path, recording_id):
    ms, previous, count = [], None, 0
    with open(path, newline="", encoding="utf-8-sig") as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != ["time_ms", "state"]:
            raise ValueError("CSV header must be time_ms,state")
        for i, row in enumerate(rows):
            if set(row) != {"time_ms", "state"} or row["time_ms"] is None:
                raise ValueError(f"invalid CSV at row {i+2}")
            timestamp = float(row["time_ms"])
            expected = "up" if i % 2 else "down"
            if row["state"] != expected or not math.isfinite(timestamp):
                raise ValueError(f"row {i+2}: expected a finite timestamp and {expected}")
            if previous is not None:
                ms.append(timestamp - previous)
            previous = timestamp
            count += 1
    if not count or count % 2:
        raise ValueError("capture must end with a release")
    result = {"id": recording_id, "ms": ms}
    kh.validate_record(result, labelled=False)
    return result


def correct(corpus, recording, text):
    if not isinstance(corpus, list):
        raise ValueError("expected an array of recordings")
    ms = kh.validate_record(recording, labelled=False)
    new = dict(recording, text=kh.normalize(text))
    kh.validate_record(new)
    rows = list(corpus)
    changes = new.get("history", [])
    seen = set()
    position = len(rows)
    previous = None
    for i, row in enumerate(rows):
        kh.validate_record(row)
        if row["id"] in seen:
            raise ValueError("duplicate recording id in calibration")
        seen.add(row["id"])
        if row["id"] == new["id"]:
            if kh.trace(row["ms"]) != ms:
                raise ValueError("recording id is already associated with different timings")
            previous = kh.normalize(row["text"])
            new = dict(row, text=new["text"])
            changes = row.get("history", [])
            position = i
    if not isinstance(changes, list):
        raise ValueError("invalid correction history")
    if previous == new["text"]:
        return rows
    new["history"] = [*changes, {"previous_text": previous, "confirmed_text": new["text"]}]
    rows[position:position+1] = [new]
    return rows


def evaluate(train, holdout, words):
    learned = kh.fit(train)
    if not isinstance(holdout, list) or not holdout:
        raise ValueError("holdout requires a nonempty array of labelled records")
    ids = {r["id"] for r in train}
    hashes = {kh.timing_id(r["ms"]) for r in train}
    # Fit the global ITU unit on calibration only, giving the fixed-ratio baseline
    # the same dictionary and a chance to match the operator's overall speed.
    log_units = [math.log(x/kh.RATIOS[k]) for r in train for x,k in zip(r["ms"],kh.labels(r["text"]))]
    unit = math.exp(statistics.fmean(log_units))
    models = {"trained": learned, "fixed": kh.fixed(unit)}
    report = {"n_train": len(train), "n_test": len(holdout), "fixed_unit_ms": unit,
              "trained": {"exact":0,"top3":0,"review":0}, "fixed":{"exact":0,"top3":0,"review":0}, "rows":[]}
    known = {kh.normalize(w) for w in words}
    for record in holdout:
        ms = kh.validate_record(record)
        digest = kh.timing_id(ms)
        if record["id"] in ids or digest in hashes:
            raise ValueError("reused recording id or identical timing sequence across split/test")
        ids.add(record["id"])
        hashes.add(digest)
        expected = kh.normalize(record["text"])
        row = {"id": record["id"], "expected": expected, "in_vocabulary": set(expected.split()) <= known}
        for name, model in models.items():
            result = kh.decode(model, ms, words, top=3)
            texts = [c["text"] for c in result["choices"]]
            row[name] = texts[0] if texts else None
            report[name]["exact"] += row[name] == expected
            report[name]["top3"] += expected in texts
            report[name]["review"] += result["status"] != "decoded"
        report["rows"].append(row)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="cmd", required=True)
    commands = {
        "record": ([], "key a phrase with the mouse in a POSIX terminal"),
        "import-edges": (["csv"], "convert time_ms,state key edges to a recording"),
        "train": (["corpus"], "fit all five timing distributions"),
        "decode": (["model", "words", "recording"], "rank compatible dictionary phrases"),
        "correct": (["corpus", "recording", "text"], "confirm transcription and write revised calibration corpus"),
        "evaluate": (["corpus", "holdout", "words"], "compare held-out complete recordings with fixed ratios")}
    for command, (fields, help_) in commands.items():
        p = subs.add_parser(command, help=help_)
        for field in fields:
            p.add_argument(field)
        p.add_argument("-o", "--output", help="write to a new JSON file (default: stdout)")
        if command in ("import-edges", "record"):
            p.add_argument("--id", required=True, help="unique recording id")
        if command == "decode":
            p.add_argument("--top", type=int, default=5)
            p.add_argument("--scale", type=float, default=1.0, help="duration multiplier at playback/practice speed")
    a = parser.parse_args(argv)
    try:
        if a.cmd == "record":
            from terminal_key import capture
            value = capture(a.id)
        elif a.cmd == "import-edges":
            value = import_edges(a.csv, a.id)
        elif a.cmd == "train":
            value = kh.fit(load(a.corpus))
        elif a.cmd == "correct":
            value = correct(load(a.corpus), load(a.recording), a.text)
        elif a.cmd == "evaluate":
            value = evaluate(load(a.corpus), load(a.holdout), vocabulary(a.words))
        else:
            model, rec = load(a.model), load(a.recording)
            duration = kh.validate_record(rec, labelled=False)
            value = kh.decode(model, duration, vocabulary(a.words), a.top, a.scale)
            value.update(recording=rec["id"], timing_sha256=kh.timing_id(duration), scale=a.scale)
        emit(value, a.output)
    except (OSError, ValueError, csv.Error) as err:
        parser.exit(2, f"keyhand: {err}\n")


if __name__ == "__main__":
    main()
