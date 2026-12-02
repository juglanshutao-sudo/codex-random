"""CSV data contract, model serialization and human review of decoded periods."""
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import tempfile

import numpy as np

from engine import GaussianHMM, infer, viterbi

SCHEMA = "motion-states/1"
DECISION_FIELDS = ["analysis", "sequence", "start", "end", "state", "reviewer", "note"]


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def json_text(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_csv(path, fields, exact=True):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or len(set(reader.fieldnames)) != len(reader.fieldnames) or not set(fields) <= set(reader.fieldnames) or (exact and set(fields) != set(reader.fieldnames)):
            raise ValueError(f"{path.name} 需要列 {', '.join(fields)}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path.name} 行 {reader.line_num} 列数不符")
            yield reader.line_num, row


def observations(path):
    series = {}
    for line, row in read_csv(path, ["sequence", "tick", "value"]):
        try:
            name = row["sequence"].strip()
            tick = int(row["tick"])
            value = float(row["value"])
            if not name or not math.isfinite(value):
                raise ValueError()
        except ValueError:
            raise ValueError(f"{path.name} 行 {line} 的序列、采样号或读数无效") from None
        times, values = series.setdefault(name, ([], []))
        if times and tick != times[-1] + 1:
            raise ValueError(f"{name} 行 {line} 采样号应为 {times[-1]+1}；断档请另起序列")
        times.append(tick)
        values.append(value)
    if not series:
        raise ValueError("观测文件为空")
    return series


def save_model(path, model, info, settings):
    payload = {"schema": SCHEMA, "labels": [f"S{i}" for i in range(len(model.mean))],
               "parameters": model.to_dict(), "fit": info, "settings": settings}
    write_new_json(path, payload)


def write_new_json(path, payload):
    data = json_text(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.link(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def read_model(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != SCHEMA or not isinstance(data.get("parameters"), dict):
        raise ValueError("模型格式或版本未知")
    if set(data["parameters"]) != {"initial", "transition", "mean", "variance"}:
        raise ValueError("模型缺少或多出参数")
    model = GaussianHMM(**data["parameters"])
    labels = data.get("labels")
    if not isinstance(labels, list) or len(labels) != len(model.mean) or not all(isinstance(s, str) and s.strip() for s in labels) or len(set(labels)) != len(labels):
        raise ValueError("每个状态需要一个唯一的非空名称")
    return model, labels


def runs(keys):
    """Contiguous half-open index spans with the same value."""
    start = 0
    for i in range(1, len(keys)+1):
        if i == len(keys) or keys[i] != keys[start]:
            yield start, i, keys[start]
            start = i


def read_decisions(path, token, series, k):
    by_point = {}
    if path is None:
        return by_point
    for line, row in read_csv(path, DECISION_FIELDS):
        name = row["sequence"]
        if row["analysis"] != token or name not in series:
            raise ValueError(f"复核行 {line} 来源不匹配，请使用对应分析的模板")
        if not row["state"].strip():
            if row["reviewer"].strip() or row["note"].strip():
                raise ValueError(f"复核行 {line} 缺少确认状态编号")
            continue
        try:
            start, end, state = (int(row[f]) for f in ("start","end","state"))
            times = series[name][0]
            if not times[0] <= start <= end <= times[-1] or not 0 <= state < k or not row["reviewer"].strip() or not row["note"].strip():
                raise ValueError()
        except ValueError:
            raise ValueError(f"复核行 {line} 需要有效闭区间、状态编号、审核人和依据") from None
        for tick in range(start, end+1):
            if (name, tick) in by_point:
                raise ValueError(f"复核行 {line} 与已确认区段重叠")
            by_point[name, tick] = state, row["reviewer"], row["note"]
    return by_point


def decode(model_path, data_path, output, threshold=.8, decisions=None, reference=None, alpha=.1):
    if output.exists():
        raise ValueError(f"输出目录已存在 {output}；请使用新目录")
    if not math.isfinite(threshold) or not 0 < threshold <= 1:
        raise ValueError("置信阈值应在 (0,1] 内")
    if not math.isfinite(alpha) or not 0 < alpha < 1:
        raise ValueError("班次警示水平应在 (0,1) 内")
    model, labels = read_model(model_path)
    series = observations(data_path)
    k = len(labels)
    fingerprints = {"model": digest(model_path.read_bytes()), "observations": digest(data_path.read_bytes())}
    if reference is not None:
        from calibration import load_reference, rank_shift
        peers = load_reference(reference, fingerprints["model"], fingerprints["observations"])
    token = digest((SCHEMA + json.dumps(fingerprints,sort_keys=True) + repr(float(threshold))).encode())
    edits = read_decisions(decisions, token, series, k)
    points, spans, queue, template, summaries = [], [], [], [], []
    for name, (ticks, x) in series.items():
        score, posterior, _ = infer(model, x)
        trajectory = viterbi(model, x)
        marginal = posterior.argmax(axis=1)
        confidence = posterior.max(axis=1)
        effective = []
        flag = []
        for i, tick in enumerate(ticks):
            raw = int(trajectory[i])
            state, reviewer, note = edits.get((name,tick), (raw, "", ""))
            reasons = []
            if confidence[i] < threshold:
                reasons.append("low_posterior")
            if raw != marginal[i]:
                reasons.append("decoder_disagreement")
            flag.append("+".join(reasons))
            row = {"sequence": name, "tick": tick, "value": x[i], "viterbi": raw, "map": int(marginal[i]),
                   "p_map": float(confidence[i]), "p_viterbi": float(posterior[i,raw]), "flag": flag[-1],
                   "effective": state, "label": labels[state], "reviewer": reviewer, "note": note}
            row.update({f"p{i_state}": float(p) for i_state, p in enumerate(posterior[i])})
            points.append(row)
            effective.append(state)
        for start, end, state in runs(effective):
            spans.append(dict(sequence=name, start=ticks[start], end=ticks[end-1], n=end-start,
                              state=state, label=labels[state], mean_value=float(np.mean(x[start:end]))))
        for start, end, flagged in runs([bool(reason) for reason in flag]):
            if flagged:
                interval = dict(sequence=name, start=ticks[start], end=ticks[end-1])
                reasons = sorted({r for reasons in flag[start:end] for r in reasons.split("+")})
                queue.append(dict(**interval, n=end-start, reasons="+".join(reasons),
                                  min_p_map=float(confidence[start:end].min())))
                template.append(dict(analysis=token, **interval, state="", reviewer="", note=""))
        summaries.append({"sequence":name, "n": len(ticks), "log_density":score,
                          "mean_log_density":score/len(ticks), "flagged":sum(map(bool, flag)),
                          "state_samples":np.bincount(effective,minlength=k).tolist()})
        if reference is not None:
            p, ref_count = rank_shift(-score/len(ticks), len(ticks), peers)
            summaries[-1]["reference_count"] = ref_count
            summaries[-1]["rank_p"] = p
            summaries[-1]["distribution_alert"] = None if p is None else p <= alpha
    summary = {"schema":SCHEMA, "analysis":token, "sha256":fingerprints, "threshold":threshold,
               "state_labels":labels, "reviewed_points":len(edits), "sequences":summaries}
    if reference is not None:
        summary.update(reference_sha256=digest(reference.read_bytes()), reference_alpha=alpha)
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix=".decode-",dir=output.parent))
    try:
        write_csv(temp/"points.csv", list(points[0]), points)
        write_csv(temp/"segments.csv", list(spans[0]), spans)
        write_csv(temp/"queue.csv", ["sequence","start","end","n","reasons","min_p_map"], queue)
        write_csv(temp/"review-template.csv", DECISION_FIELDS, template)
        (temp/"summary.json").write_text(json_text(summary),encoding="utf-8")
        if decisions is not None:
            shutil.copyfile(decisions,temp/"submitted-review.csv")
        temp.rename(output)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    return summary
