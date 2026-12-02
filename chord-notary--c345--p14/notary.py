"""和弦注记员 • 可追溯的符号音乐标注台"""
import argparse
import bisect
import contextlib
import csv
import fcntl
import io
import json
import math
import os
from pathlib import Path
import sys
import tempfile

from core import fingerprint, sounding_label, text_field, train
from decoder import decode
from review import apply_sheet, pack, record


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


@contextlib.contextmanager
def writer(path):
    # Serialize read/modify/write cycles across processes, including across rename.
    descriptor = os.open(Path(path).parent, os.O_RDONLY)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield
    finally:
        os.close(descriptor)


def put(path, body):
    path = Path(path)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as file:
        name = file.name
        try:
            file.write(body)
            file.flush()
            os.fsync(file.fileno())
        except BaseException:
            os.unlink(name)
            raise
    try:
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def save_new(path, body):
    with writer(path):
        if Path(path).exists():
            raise ValueError(f"输出已存在，请选择新路径：{path}")
        put(path, body)


def dump(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def observe(score):
    edges = score["edges"]
    if (not text_field(score["title"]) or not isinstance(edges, list) or len(edges) < 2
            or not all(number(e) for e in edges) or any(a >= b for a, b in zip(edges, edges[1:]))):
        raise ValueError("乐谱需要标题与至少两个严格递增的有限拍位")
    weights = [[0.] * 12 for _ in edges[1:]]
    evidence = [[] for _ in weights]
    seen = set()
    if not isinstance(score["notes"], list):
        raise ValueError("notes 应为音符数组")
    for name, start, end, pitch in score["notes"]:
        if (not text_field(name) or name in seen or not number(start) or not number(end)
                or not edges[0] <= start < end <= edges[-1] or type(pitch) is not int or not 0 <= pitch <= 127):
            raise ValueError(f"音符编号重复、长度或音高非法：{name!r}")
        seen.add(name)
        for idx in range(bisect.bisect_right(edges, start) - 1, bisect.bisect_left(edges, end)):
            overlap = min(end, edges[idx + 1]) - max(start, edges[idx])
            weights[idx][pitch % 12] += overlap
            evidence[idx].append([name, pitch, overlap])
    return weights, evidence


def model_from(path):
    m = read(path)
    if m["format"] != "chord-model/1":
        raise ValueError("模型版本不兼容")
    k = len(m["labels"])
    if (not isinstance(m["labels"], list) or not k or not all(map(sounding_label, m["labels"]))
            or len(set(m["labels"])) != k):
        raise ValueError("训练标签非法")
    def distribution(row, size):
        return len(row) == size and all(number(x) and x > 0 for x in row) and math.isclose(sum(row), 1.)
    for name, dim in [("emission", 12), ("transition", k)]:
        if len(m[name]) != k or not all(distribution(r, dim) for r in m[name]):
            raise ValueError(f"模型参数错误：{name}")
    if not all(distribution(m[name], k) for name in ["initial", "frequency"]):
        raise ValueError("模型先验参数错误")
    return m


def timeline(model_path, score_path):
    model = model_from(model_path)
    score = read(score_path)
    weights, evidence = observe(score)
    rows = decode(model, weights)
    for i, r in enumerate(rows):
        r.update(segment=i + 1, start=score["edges"][i], end=score["edges"][i + 1],
                 notes=evidence[i], final=r["model_label"], edits=[])
    return {"format": "chord-timeline/1", "title": score["title"], "model_sha256": fingerprint(model_path),
            "score_sha256": fingerprint(score_path), "training_sha256": model["source_sha256"], "rows": rows}


def opened(path):
    result = read(path)
    if result["format"] != "chord-timeline/1":
        raise ValueError("时间表版本不兼容")
    return result


def show(doc, review=False, segment=None):
    out = io.StringIO()
    tsv = csv.writer(out, delimiter="\t", lineterminator="\n")
    tsv.writerow(["格", "起拍", "止拍", "局部", "序列", "当前", "路径边缘概率", "复核原因", "候选(最多3个)", "音符编号:MIDI/重叠拍", "修改数"])
    if segment is not None and not 1 <= segment <= len(doc["rows"]):
        raise ValueError("片段编号超出范围")
    for row in doc["rows"]:
        if segment is not None and row["segment"] != segment:
            continue
        if review and not row["flags"]:
            continue
        probs = row["posterior"]
        tsv.writerow([row["segment"], row["start"], row["end"], row["local_label"], row["model_label"],
                      row["final"], f'{probs[row["model_label"]]:.3f}', "、".join(row["flags"]) or "—",
                      " ".join(f"{l}={p:.2f}" for l, p in list(probs.items())[:3]),
                      " ".join(f"{n}:{m}/{v:g}" for n,m,v in row["notes"]) or "静音", len(row["edits"])])
        if segment is not None:
            tsv.writerow(["路径前驱", row["context"]["from"], "转移或起始概率", f'{row["context"]["probability"]:.4f}'])
            for change in row["edits"]:
                tsv.writerow(["修改", change["utc"], change["from"], change["to"], change["reason"]])
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    def command(name, help_text, fields):
        sub = commands.add_parser(name, help=help_text, description=help_text)
        for field in fields.split():
            sub.add_argument(field)
        return sub
    command("train", "从带标 TSV 学习，保存模型 JSON", "corpus model")
    command("annotate", "标注给定拍位与 MIDI 事件，创建时间表 JSON", "model score timeline")
    display = command("show", "重开时间表，查看模型、编辑和来源", "timeline")
    display.add_argument("--review", action="store_true", help="仅显示带复核提示的片段")
    display.add_argument("--segment", type=int, help="展开指定片段的编辑与路径")
    edit = command("correct", "更正当前标签，可输入训练集外的新标签", "timeline")
    edit.add_argument("segment", type=int)
    edit.add_argument("label")
    edit.add_argument("--reason", required=True, help="修订依据")
    edit.add_argument("--expect", help="仅当当前标签匹配时写入")
    command("export", "导出可用制表软件打开的 UTF-8 TSV", "timeline output")
    review = command("review-pack", "导出待复核的音符证据与可回填的决定", "model timeline output")
    review.add_argument("--all", action="store_true", help="导出全部格，包括已核和没有提示的格")
    command("apply-review", "整批应用复核表中填写的决定", "timeline sheet")
    a = parser.parse_args()
    if a.cmd == "train":
        save_new(a.model, dump(train(a.corpus)))
    elif a.cmd == "annotate":
        save_new(a.timeline, dump(timeline(a.model, a.score)))
    elif a.cmd == "show":
        print(show(opened(a.timeline), a.review, a.segment), end="")
    elif a.cmd == "export":
        save_new(a.output, show(opened(a.timeline)))
    elif a.cmd == "review-pack":
        doc = opened(a.timeline)
        if fingerprint(a.model) != doc["model_sha256"]:
            raise ValueError("时间表与模型指纹不匹配")
        save_new(a.output, pack(doc, model_from(a.model), a.all))
    elif a.cmd == "apply-review":
        with writer(a.timeline):
            doc = opened(a.timeline)
            count = apply_sheet(doc, a.sheet)
            if count:
                put(a.timeline, dump(doc))
        print(f"已保存 {count} 项复核决定")
    elif a.cmd == "correct":
        with writer(a.timeline):
            doc = opened(a.timeline)
            if not 1 <= a.segment <= len(doc["rows"]):
                raise ValueError("片段编号超出范围")
            r = doc["rows"][a.segment - 1]
            if a.expect is not None and a.expect != r["final"]:
                raise ValueError(f'当前标签已经是 {r["final"]}，请重开后核对')
            record(r, a.label, a.reason)
            put(a.timeline, dump(doc))
        print(f"已保存第 {a.segment} 格，当前 {a.label}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError, IndexError, csv.Error) as exc:
        sys.exit(f"错误：{exc}")
