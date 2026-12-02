"""Train, segment, review and evaluate an offline sentence boundary model."""
import argparse
import json
import math
import os
import sys
import tempfile
from pathlib import Path

from core import IDENTITY_SCHEME, LEGACY_SCHEMA, SCHEMA, PROFILES, active_candidates, candidate_weights, dump, evaluate, fit, probability, read_documents, source_hash


def read_text(path):
    return Path(path).read_bytes().decode("utf-8")


def save(value, filename):
    content = dump(value).encode("utf-8")
    if filename is None:
        sys.stdout.buffer.write(content)
        return
    path = Path(filename)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as fp:
        temporary = Path(fp.name)
        try:
            fp.write(content)
            fp.flush()
            os.fsync(fp.fileno())
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def load_model(path):
    model = json.loads(read_text(path))
    if not isinstance(model, dict) or model.get("schema") not in (SCHEMA, LEGACY_SCHEMA):
        raise ValueError("unrecognized model format")
    if model["schema"] == SCHEMA and model.get("identity_scheme") != IDENTITY_SCHEME:
        raise ValueError("unknown training identity scheme")
    profile = model.get("candidate_profile", "punctuation")
    if profile not in PROFILES or (model["schema"] == LEGACY_SCHEMA and profile != "punctuation"):
        raise ValueError("unknown candidate profile")
    fields = ["weights", "structure_weights"] if profile == "structure" else ["weights"]
    for field in fields:
        weights = model.get(field)
        if not isinstance(weights, dict) or not weights or any(
            type(v) not in (int, float) or not math.isfinite(v) for v in weights.values()
        ):
            raise ValueError("invalid model weights")
    train = model.get("training")
    if not isinstance(train, list) or not train or any(
        not isinstance(row, dict) or any(not isinstance(row.get(k), str)
                                          for k in ("id", "identity", "sha256")) for row in train
    ):
        raise ValueError("invalid training provenance")
    return model


def segment(model, doc_id, text, limit, corrections=()):
    if not doc_id.strip():
        raise ValueError("empty document id")
    overrides = {}
    for edit in corrections:
        if edit["id"] != doc_id or edit["text"] != text:
            raise ValueError("feedback applies to a different document or source revision")
        overrides.update(edit["labels"])
    decisions = []
    span_ends = []
    profile = model.get("candidate_profile", "punctuation")
    confirmed = 0
    for c in active_candidates(text, profile):
        e = c["end"]
        weights = candidate_weights(model, c)
        p = probability(weights, c["features"])
        confirmed += int(e in overrides)
        predicted = int(p >= .5)
        if overrides.get(e, predicted):
            span_ends.append(e)
        contributions = sorted(((key, weights.get(key, 0.0)) for key in c["features"]),
                               key=lambda item: -abs(item[1]))[:3]
        decisions.append({"end": e, "mark_start": c["mark_start"], "mark_end": c["mark_end"],
                          "left": text[max(0, e-38):e], "right": text[e:e+38],
                          "p_boundary": p, "prediction": predicted, "decision": overrides.get(e),
                          "largest_logit_terms": dict(contributions)})
        if "kind" in c:
            decisions[-1]["kind"] = c["kind"]
    if confirmed != len(overrides):
        raise ValueError("feedback contains an offset outside this candidate profile")
    if text:
        span_ends.append(len(text))
    spans = []
    start = 0
    for end in span_ends:
        spans.append({"start": start, "end": end, "text": text[start:end]})
        start = end
    decisions.sort(key=lambda r: (abs(r["p_boundary"] - .5), r["end"]))
    return {"schema": "period-clerk.review.v1", "id": doc_id, "sha256": source_hash(text),
            "offsets": "Unicode code points, zero-based [start,end)", "source_length": len(text),
            "candidate_count": len(decisions), "confirmed_count": len(overrides), "segments": spans, "review": decisions[:limit]}


def validated_edits(review, text):
    if not isinstance(review, dict) or review.get("schema") != "period-clerk.review.v1":
        raise ValueError("invalid review format")
    if review.get("sha256") != source_hash(text):
        raise ValueError("source hash mismatch: use the exact reviewed UTF-8 text")
    id_ = review.get("id")
    if not isinstance(id_, str) or not id_.strip():
        raise ValueError("missing document id")
    items = review.get("review")
    if not isinstance(items, list):
        raise ValueError("invalid review items")
    positions = {c["end"]: (c["mark_start"], c["mark_end"]) for c in active_candidates(text, "structure")}
    labels = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("invalid review item")
        label = item.get("decision")
        if label is None:
            continue
        e = item.get("end")
        if type(e) is not int or e not in positions or e in labels:
            raise ValueError("duplicate or invalid candidate offset")
        if (item.get("mark_start"), item.get("mark_end")) != positions[e]:
            raise ValueError("candidate marker no longer matches source")
        if type(label) is not int or label not in (0, 1):
            raise ValueError("decision must be 0, 1 or null")
        labels[e] = label
    if not labels:
        raise ValueError("no confirmed labels: change decision to 0 or 1")
    return {"schema": "period-clerk.feedback.v1", "sha256": source_hash(text),
            "id": id_, "text": text, "labels": [{"end": e, "decision": v} for e, v in sorted(labels.items())]}


def load_edits(paths):
    edits = []
    seen = {}
    for path in paths:
        record = json.loads(read_text(path))
        if not isinstance(record, dict) or record.get("schema") != "period-clerk.feedback.v1":
            raise ValueError("unrecognized feedback")
        id_, text, labels = record.get("id"), record.get("text"), record.get("labels")
        if not isinstance(id_, str) or not id_.strip() or not isinstance(text, str):
            raise ValueError("invalid feedback source")
        if record.get("sha256") != source_hash(text) or not isinstance(labels, list) or not labels:
            raise ValueError("feedback source hash mismatch or empty labels")
        allowed = {c["end"] for c in active_candidates(text, "structure")}
        parsed = {}
        for row in labels:
            if not isinstance(row, dict):
                raise ValueError("invalid feedback label")
            e, value = row.get("end"), row.get("decision")
            if type(e) is not int or e not in allowed or type(value) is not int or value not in (0, 1):
                raise ValueError("invalid feedback label")
            if e in parsed or seen.get((id_, e), value) != value:
                raise ValueError("duplicate or conflicting feedback labels")
            parsed[e] = value
            seen[id_, e] = value
        edits.append({"id": id_, "text": text, "labels": parsed})
    return edits


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    subs = cli.add_subparsers(dest="command", required=True)
    tr = subs.add_parser("train", help="train on fully labelled JSONL documents")
    tr.add_argument("data")
    tr.add_argument("model")
    tr.add_argument("--candidates", choices=PROFILES, default="structure", help="structure includes punctuation plus editorial anchors (default)")
    tr.add_argument("--feedback", action="append", default=[], metavar="JSON")
    seg = subs.add_parser("segment", help="return lossless spans and a review queue")
    seg.add_argument("model")
    seg.add_argument("text")
    seg.add_argument("--id", help="stable document id (default: filename)")
    seg.add_argument("--limit", type=int, help="keep N most uncertain review candidates (default: all)")
    seg.add_argument("--apply", action="append", default=[], metavar="FEEDBACK",
                     help="honor confirmed labels for this exact source")
    seg.add_argument("-o", "--output")
    co = subs.add_parser("correct", help="convert edited decisions to reusable sparse feedback")
    co.add_argument("text")
    co.add_argument("review")
    co.add_argument("output")
    ev = subs.add_parser("score", help="evaluate on separate labelled documents")
    ev.add_argument("model")
    ev.add_argument("data")
    ev.add_argument("-o", "--output")
    a = cli.parse_args(argv)
    try:
        if a.command == "train":
            inputs, output = [a.data, *a.feedback], a.model
        elif a.command == "segment":
            inputs, output = [a.model, a.text, *a.apply], a.output
        elif a.command == "correct":
            inputs, output = [a.text, a.review], a.output
        else:
            inputs, output = [a.model, a.data], a.output
        if output is not None:
            destination = Path(output)
            for name in inputs:
                if destination.resolve() == Path(name).resolve() or (destination.exists() and Path(name).exists() and destination.samefile(name)):
                    raise ValueError("output would overwrite an input")
        if a.command == "train":
            save(fit(read_documents(a.data), load_edits(a.feedback), a.candidates), a.model)
        elif a.command == "segment":
            if a.limit is not None and a.limit < 0:
                raise ValueError("limit must be nonnegative")
            save(segment(load_model(a.model), a.id if a.id is not None else Path(a.text).name,
                         read_text(a.text), a.limit, load_edits(a.apply)), a.output)
        elif a.command == "correct":
            save(validated_edits(json.loads(read_text(a.review)), read_text(a.text)), a.output)
        else:
            save(evaluate(load_model(a.model), read_documents(a.data)), a.output)
    except (OSError, ValueError, OverflowError) as err:
        cli.exit(2, f"period-clerk: {err}\n")


if __name__ == "__main__":
    main()
