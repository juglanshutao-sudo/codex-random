"""Spreadsheet review of immutable model predictions and source notes."""
import csv
import datetime
import io

from core import text_field


FIELDS = [
    "segment", "start", "end", "model_label", "expected", "revision", "path_p",
    "reasons", "witnesses", "candidates", "notes", "decision", "reason",
    "score_sha256", "model_sha256",
]


def pack(doc, model, include_all):
    out = io.StringIO()
    sheet = csv.DictWriter(out, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
    sheet.writeheader()
    emission = dict(zip(model["labels"], model["emission"]))
    for row in doc["rows"]:
        label = row["model_label"]
        duration = row["end"] - row["start"]
        witnesses = []
        if label != "N":
            for name, pitch, overlap in row["notes"]:
                likelihood = emission[label][pitch % 12]
                if likelihood < 0.08 and overlap >= duration / 2:
                    witnesses.append(f"{name}:{pitch} ({overlap:g}/{duration:g}, p={likelihood:.3f})")
        reasons = list(row["flags"])
        if witnesses:
            reasons.append("持续低频音")
        if not include_all and (not reasons or row["edits"]):
            continue
        sheet.writerow({
            "segment": row["segment"], "start": row["start"], "end": row["end"],
            "model_label": label, "expected": row["final"], "revision": len(row["edits"]),
            "path_p": row["posterior"][label], "reasons": "、".join(reasons),
            "witnesses": " | ".join(witnesses),
            "candidates": " ".join(f"{k}={v:.3f}" for k, v in row["posterior"].items()),
            "notes": " ".join(f"{n}:{m}/{v:g}" for n, m, v in row["notes"]),
            "score_sha256": doc["score_sha256"], "model_sha256": doc["model_sha256"],
        })
    return out.getvalue()


def record(row, label, reason):
    if not text_field(label) or not text_field(reason):
        raise ValueError("需单行标签与修订原因")
    row["edits"].append({
        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "from": row["final"], "to": label, "reason": reason,
    })
    row["final"] = label


def apply_sheet(doc, path):
    """Validate all incoming decisions before changing the in-memory timeline."""
    changes = []
    seen = set()
    with open(path, encoding="utf-8-sig", newline="") as f:
        sheet = csv.DictReader(f, delimiter="\t", strict=True)
        if sheet.fieldnames is None or sorted(sheet.fieldnames) != sorted(FIELDS):
            raise ValueError("复核表缺列、重列或格式不兼容")
        for fields in sheet:
            if None in fields or None in fields.values():
                raise ValueError(f"复核表第 {sheet.line_num} 行字段数错误")
            if any(fields[key] != doc[key] for key in ("score_sha256", "model_sha256")):
                raise ValueError("乐谱或模型指纹不匹配")
            segment = int(fields["segment"])
            if segment in seen or not 1 <= segment <= len(doc["rows"]):
                raise ValueError(f"片段编号重复或不存在：{segment}")
            seen.add(segment)
            label, reason = fields["decision"], fields["reason"]
            if not label and not reason:
                continue
            if not text_field(label) or not text_field(reason):
                raise ValueError(f"第 {segment} 格需同时填写单行 decision 和 reason")
            row = doc["rows"][segment - 1]
            if row["final"] != fields["expected"] or len(row["edits"]) != int(fields["revision"]):
                raise ValueError(f"第 {segment} 格已修改，请重新导出复核表")
            changes.append((row, label, reason))
    for row, label, reason in changes:
        record(row, label, reason)
    return len(changes)
