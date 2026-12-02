"""Compare a rehearsal's observed step intervals with a fixed two-lamp score."""
import csv
from hashlib import sha256
import json
import re

from score import MAX_MS, ScoreError

FIELDS = ("score_sha256", "to", "dark_ms", "latest_nominal_start_ms", "light_ms",
          "observed_start_ms", "observed_ready_ms")


def worksheet(show, perf):
    key = json.dumps(show, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    score_id = sha256(key.encode("utf-8")).hexdigest()
    for w in perf.windows:
        yield {"score_sha256": score_id, "to": w["to"], "dark_ms": w["start_ms"],
               "latest_nominal_start_ms": w["start_ms"]+w["margin_ms"],
               "light_ms": w["deadline_ms"], "observed_start_ms": "", "observed_ready_ms": ""}


def observed_ms(value, gate, field):
    if value is None or not re.fullmatch(r"[0-9]{1,9}", value.strip()):
        raise ScoreError(f"{gate} 的 {field} 需要从开演计的整数毫秒。")
    value = int(value)
    if value > 2*MAX_MS:
        raise ScoreError(f"{gate} 的 {field} 超过 48 小时。")
    return value


def audit(show, perf, sheet):
    expected = {row["to"]:row for row in worksheet(show, perf)}
    readings = {}
    with sheet.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None or sorted(reader.fieldnames) != sorted(FIELDS):
            raise ScoreError("列名不符。请用 build 输出的 rehearsal.csv 填写实测。")
        for line, row in enumerate(reader, 2):
            gate = row["to"]
            if gate not in expected or gate in readings or None in row:
                raise ScoreError(f"第 {line} 行的孔位缺失、重复、多余或与此谱不符。")
            plan = expected[gate]
            if any(row[field] != str(plan[field]) for field in FIELDS[:5]):
                raise ScoreError(f"{gate} 的作品或计划栏不符。请按当前版本重新取表。")
            start = observed_ms(row["observed_start_ms"], gate, "observed_start_ms")
            ready = observed_ms(row["observed_ready_ms"], gate, "observed_ready_ms")
            if ready <= start:
                raise ScoreError(f"{gate} 完成时刻须晚于开始时刻。")
            readings[gate] = start, ready
    missing = expected.keys()-readings.keys()
    if missing:
        raise ScoreError("缺少排练记录：" + "、".join(sorted(missing)))

    moves = []
    for w in perf.windows:
        start, ready = readings[w["to"]]
        slack = w["deadline_ms"]-ready
        start_offset = start-w["start_ms"]
        travel = ready-start
        issues = []
        if start_offset < 0:
            issues.append("before_dark")
        if slack < 0:
            issues.append("late_ready")
        moves.append({"from": w["from"], "to": w["to"], "bank": w["bank"],
                      "observed_start_ms": start, "observed_ready_ms": ready,
                      "start_offset_ms": start_offset, "travel_ms": travel,
                      "travel_over_plan_ms": travel-(w["ready_ms"]-w["start_ms"]),
                      "ready_margin_ms": slack, "issues": issues})
    return {"title": show["title"], "moves": moves,
            "conflicting_moves": sum(bool(m["issues"]) for m in moves),
            "minimum_ready_margin_ms": min((m["ready_margin_ms"] for m in moves), default=None)}


def describe(result):
    lines = [f"{result['title']}  ·  核对 {len(result['moves'])} 条换片记录"]
    for move in result["moves"]:
        problems = []
        if "before_dark" in move["issues"]:
            problems.append(f"提前 {-move['start_offset_ms']} ms 走片")
        if "late_ready" in move["issues"]:
            problems.append(f"亮灯时尚差 {-move['ready_margin_ms']} ms")
        verdict = "，".join(problems) if problems else ("恰好完成" if move["ready_margin_ms"] == 0 else "窗口内")
        lines.append(f"{move['from']} → {move['to']}  启动相对熄灯 {move['start_offset_ms']:+d} ms  "
                     f"走片 {move['travel_ms']} ms  亮灯前余量 {move['ready_margin_ms']:+d} ms  {verdict}")
    lines.append(f"冲突 {result['conflicting_moves']} 处")
    return "\n".join(lines)
