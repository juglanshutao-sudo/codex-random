#!/usr/bin/env python3
"""Offline, deterministic, one-switch row/column rehearsal. Python 3.10+."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys


class InputError(ValueError):
    pass


def require(test, message):
    if not test:
        raise InputError(message)


def integer(value, name, low, high):
    require(type(value) is int and low <= value <= high,
            f"{name} must be an integer in [{low}, {high}]")
    return value


def string(value, name):
    require(isinstance(value, str) and value.strip(), f"{name} must be nonempty text")
    return value


def id_key(value, name):
    if type(value) is int:
        return str(value)
    return string(value, name)


def fields(value, name, required, optional=()):
    require(isinstance(value, dict), f"{name} must be an object")
    require(not (set(required) - value.keys()), f"{name} missing required fields: {required}")
    unknown = value.keys() - set(required) - set(optional)
    require(not unknown, f"{name} unknown fields: {sorted(unknown)}")


def read_json(path):
    def unique(pairs):
        out = {}
        for key, value in pairs:
            require(key not in out, f"duplicate JSON key: {key}")
            out[key] = value
        return out

    try:
        return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique,
                          parse_constant=lambda v: require(False, f"invalid JSON number: {v}"))
    except (ValueError, OSError, RecursionError) as err:
        raise InputError(f"{path}: {err}") from err


def board_data(data):
    require(isinstance(data, dict) and data.get("format") == "open-board-0.1",
            "expected an OBF open-board-0.1 object")
    grid = data.get("grid")
    require(isinstance(grid, dict), "missing OBF grid")
    rows = integer(grid.get("rows"), "rows", 1, 128)
    cols = integer(grid.get("columns"), "columns", 1, 128)
    order = grid.get("order")
    require(isinstance(order, list) and len(order) == rows, "grid row count mismatch")
    require(isinstance(data.get("buttons"), list), "buttons must be an array")
    labels, hidden = {}, set()
    for btn in data["buttons"]:
        require(isinstance(btn, dict), "button must be an object")
        key = id_key(btn.get("id"), "button id")
        require(key not in labels, f"duplicate button id {key}")
        label = btn.get("label") or btn.get("vocalization") or key
        labels[key] = string(label, "button label")
        require(type(btn.get("hidden", False)) is bool, "hidden must be boolean")
        if btn.get("hidden"):
            hidden.add(key)
    result = []
    for row in order:
        require(isinstance(row, list) and len(row) == cols, "grid column count mismatch")
        cells = []
        for value in row:
            key = None if value is None else id_key(value, "grid button id")
            require(key is None or key in labels, f"unknown grid button {key}")
            cells.append(None if key in hidden else key)
        result.append(cells)
    require(any(key is not None for row in result for key in row), "board has no visible buttons")
    return result, labels


def button_models(board):
    models = {}
    for button in board["buttons"]:
        key = id_key(button["id"], "button id")
        effects = [field for field in ("load_board", "action", "actions", "sound_id")
                   if field in button]
        if button.get("vocalization") is not None:
            require(isinstance(button["vocalization"], str), "vocalization must be text")
        text = button.get("vocalization") or button.get("label")
        models[key] = {"label": button.get("label"), "vocalization": button.get("vocalization"),
                       "effect_fields": effects,
                       "model": "unmodeled" if effects or not text else "ordinary_word"}
    return models


def output_comparison(case, trial, models):
    key = (case["selection"] or {}).get("button")
    if key is not None and models[key]["model"] == "unmodeled":
        return {"status": "unmodeled", "button": key}, None
    modeled = {"status": "no_word" if key is None else "ordinary_word", "button": key}
    matches = key == trial["observed"] if "observed" in trial else None
    return modeled, matches


def settings(data):
    keys = ["name", "period_ms", "first_extra_ms", "debounce_ms", "cycles", "initiation", "blanks"]
    fields(data, "configuration", keys)
    string(data["name"], "name")
    integer(data["period_ms"], "period_ms", 1, 60000)
    integer(data["first_extra_ms"], "first_extra_ms", 0, 60000)
    integer(data["debounce_ms"], "debounce_ms", 0, 60000)
    integer(data["cycles"], "cycles", 1, 100)
    require(data["initiation"] in ("auto", "press"), "initiation must be auto or press")
    require(data["blanks"] in ("skip", "include"), "blanks must be skip or include")
    return data


def trial_log(data, grid):
    fields(data, "log", ["source", "board_id", "trials"])
    string(data["source"], "source")
    valid = {key for row in grid for key in row if key is not None}
    trials = data["trials"]
    require(isinstance(trials, list) and 1 <= len(trials) <= 1000, "expected 1..1000 trials")
    seen, normalized = set(), []
    for t in trials:
        fields(t, "trial", ["id", "end_ms", "presses_ms"], ["target", "observed"])
        name = string(t["id"], "trial id")
        require(name not in seen, f"duplicate trial {name}")
        seen.add(name)
        end = integer(t["end_ms"], "end_ms", 0, 86400000)
        pp = t["presses_ms"]
        require(isinstance(pp, list) and len(pp) <= 10000, "expected at most 10000 presses")
        for p in pp:
            integer(p, "press timestamp", 0, end)
        require(pp == sorted(pp), f"{name}: timestamps must be nondecreasing")
        t = dict(t)
        for key in ("target", "observed"):
            if t.get(key) is not None:
                t[key] = id_key(t[key], key)
                require(t[key] in valid, f"{name}: unknown or hidden {key}")
        normalized.append(t)
    return normalized


def scan_rows(grid, cfg):
    # Keep physical OBF coordinates even when skipping empty cells and rows.
    return [(r, [(c, cell) for c, cell in enumerate(line)
                 if cell is not None or cfg["blanks"] == "include"])
            for r, line in enumerate(grid) if any(cell is not None for cell in line)]


def replay(grid, trial, cfg, budget, *, prepared_rows=None, compact=False):
    rows = scan_rows(grid, cfg) if prepared_rows is None else prepared_rows
    phase = "idle" if cfg["initiation"] == "press" else "row"
    start, idx, locked, accepted = 0, 0, None, None
    trace, inputs = [], []
    selection, finished = None, None
    period = cfg["period_ms"]

    def items():
        return rows if phase == "row" else rows[locked][1]

    def active():
        if phase == "row":
            return {"row": rows[idx % len(rows)][0] + 1}
        if phase == "cell":
            col, key = items()[idx % len(items())]
            return {"row": rows[locked][0] + 1, "col": col + 1, "button": key}
        return {}

    def deadline():
        return start + period + (cfg["first_extra_ms"] if idx == 0 else 0)

    def record(t, reason):
        require(budget[0] > 0, "replay interval limit reached; shorten the log or timing range")
        budget[0] -= 1
        if compact:
            return
        interval = {"from_ms": start, "to_ms": t, "phase": phase, **active(), "exit": reason}
        if phase in ("row", "cell"):
            interval["cycle"] = idx // len(items()) + 1
        trace.append(interval)

    def advance(t):
        nonlocal phase, start, idx, finished
        while phase in ("row", "cell") and deadline() <= t:
            at = deadline()
            expired = idx + 1 == len(items()) * cfg["cycles"]
            record(at, "timeout" if expired else "tick")
            start, idx = at, idx + 1
            if expired:
                finished, phase = at, "timeout"

    for p in trial["presses_ms"]:
        advance(p)
        if not compact:
            event = {"at_ms": p, "phase": phase, **active()}
        if phase in ("done", "timeout"):
            action = "after_terminal"
        elif accepted is not None and p - accepted < cfg["debounce_ms"]:
            action = "debounced"
        else:
            accepted = p
            if phase == "idle":
                action, new_phase = "start", "row"
            elif phase == "row":
                action, new_phase = "lock_row", "cell"
                locked = idx % len(rows)
            else:
                action, new_phase = "select", "done"
                selection, finished = active(), p
            record(p, action)
            phase, start, idx = new_phase, p, 0
        if not compact:
            inputs.append({**event, "action": action})
    advance(trial["end_ms"])
    if finished is None:
        record(trial["end_ms"], "log_end")
    target = trial.get("target")
    if phase == "done":
        key = selection["button"]
        outcome = ("blank" if key is None else "unscored" if target is None
                   else "hit" if key == target else "wrong")
    else:
        outcome = "timeout" if phase == "timeout" else "unfinished"
    return {"id": trial["id"], "target": target, "outcome": outcome, "selection": selection,
            "terminal_ms": finished, "events": inputs, "trace": trace}


def compare(board, log, configs):
    grid, labels = board_data(board)
    models = button_models(board)
    trials = trial_log(log, grid)
    require(id_key(log["board_id"], "log board_id") == id_key(board.get("id"), "OBF id"),
            "board_id mismatch")
    require(len(configs) == 2, "provide exactly two configurations")
    for cfg in configs:
        settings(cfg)
    require(configs[0]["name"] != configs[1]["name"], "configuration names must differ")
    runs = []
    budget = [250000]
    for cfg in configs:
        cases = [replay(grid, t, cfg, budget) for t in trials]
        for case, trial in zip(cases, trials):
            case["modeled_output"], case["matches_logged_output"] = output_comparison(case, trial, models)
        counts = Counter(c["outcome"] for c in cases)
        durations = [c["terminal_ms"] for c in cases if c["selection"] is not None]
        runs.append({"config": cfg, "trials": cases, "outcomes": dict(counts),
                     "selection_count": len(durations), "total_selection_ms": sum(durations)})
    differences = []
    for a, b in zip(runs[0]["trials"], runs[1]["trials"]):
        delta = (b["terminal_ms"] - a["terminal_ms"]
                 if a["selection"] is not None and b["selection"] is not None else None)
        differences.append({"id": a["id"], "different_selection": a["selection"] != b["selection"],
                            "different_outcome": a["outcome"] != b["outcome"],
                            "selection_time_change_ms": delta})
    return {"schema": 2, "button_models": models, "units": "ms", "board_id": board["id"], "grid": grid, "labels": labels,
            "logged_inputs": log, "simulated_runs": runs, "paired_differences": differences}


def analyze_timing(report, trial_id, radius):
    integer(radius, "timing radius", 1, 100)
    trial = next((t for t in report["logged_inputs"]["trials"] if t["id"] == trial_id), None)
    require(trial is not None, f"unknown trial: {trial_id}")
    pp = trial["presses_ms"]
    require(len(pp) <= 128, "timing analysis supports at most 128 presses per trial")
    bounds = [(max(t - radius, pp[i - 1] if i else 0),
               min(t + radius, pp[i + 1] if i + 1 < len(pp) else trial["end_ms"]))
              for i, t in enumerate(pp)]
    candidates = sum(hi - lo for lo, hi in bounds)
    require(candidates * max(1, len(pp)) * 2 <= 2000000,
            "timing analysis exceeds 2000000 press visits; narrow the timing range")
    results = []
    budget = [2000000]
    for run in report["simulated_runs"]:
        cfg = run["config"]
        rows = scan_rows(report["grid"], cfg)
        baseline = next(case for case in run["trials"] if case["id"] == trial_id)
        findings = []
        for i, (lo, hi) in enumerate(bounds):
            original = pp[i]
            changed = 0
            witnesses = {}
            for candidate in range(lo, hi + 1):
                if candidate == original:
                    continue
                shifted = pp.copy()
                shifted[i] = candidate
                result = replay(report["grid"], dict(trial, presses_ms=shifted), cfg, budget,
                                prepared_rows=rows, compact=True)
                if result["selection"] == baseline["selection"]:
                    continue
                changed += 1
                side = "earlier" if candidate < original else "later"
                if side not in witnesses or abs(candidate-original) < abs(witnesses[side]["shift_ms"]):
                    witnesses[side] = {"at_ms": candidate, "shift_ms": candidate-original,
                                       "selection": result["selection"], "terminal_ms": result["terminal_ms"],
                                       "presses_ms": shifted}
            findings.append({"press_number": i+1, "at_ms": original, "range_ms": [lo, hi],
                             "alternatives_checked": hi-lo, "different_selection_count": changed,
                             "nearest_change": witnesses})
        results.append({"config_name": cfg["name"], "baseline_selection": baseline["selection"],
                        "presses": findings})
    return {"trial_id": trial_id, "radius_ms": radius, "method": "one_timestamp_at_a_time",
            "comparison": "physical_selection", "runs": results}


def summary(report):
    a, b = report["simulated_runs"]
    lines = [f"按压来源  {report['logged_inputs']['source']}",
             f"固定按压重放  {a['config']['name']} → {b['config']['name']}    时间单位 ms"]
    def cell(case):
        if case["selection"] is None:
            return case["outcome"]
        pos = case["selection"]
        label = report["labels"].get(pos["button"], "空格")
        effect = "（输出未知）" if case["modeled_output"]["status"] == "unmodeled" else ""
        return f"{label}{effect}[{pos['row']},{pos['col']}] {case['outcome']} @{case['terminal_ms']}"
    for t, x, y in zip(report["logged_inputs"]["trials"], a["trials"], b["trials"]):
        target = report["labels"].get(x["target"], "未标注")
        lines.append(f"{x['id']}  目标 {target}  |  {cell(x)}  →  {cell(y)}")
    for run in (a, b):
        lines.append(f"{run['config']['name']}  {dict(run['outcomes'])}  "
                     f"已选格 {run['selection_count']} 次，从试次起点合计 {run['total_selection_ms']} ms")
    if "timing_sensitivity" in report:
        probe = report["timing_sensitivity"]
        lines.append(f"时刻敏感性  {probe['trial_id']}  各次独立移动 ±{probe['radius_ms']} ms")
        for run in probe["runs"]:
            lines.append(f"  {run['config_name']}")
            for item in run["presses"]:
                changes = []
                for w in item["nearest_change"].values():
                    pos = w["selection"]
                    name = (f"{report['labels'].get(pos['button'], '空格')}[{pos['row']},{pos['col']}]"
                            if pos is not None else "未选格")
                    changes.append(f"{w['at_ms']} ms → {name}")
                lines.append(f"    第 {item['press_number']} 下 @{item['at_ms']}  "
                             f"{item['different_selection_count']}/{item['alternatives_checked']} 个替代时刻改变选格"
                             + ("；最近变化 " + "，".join(changes) if changes else ""))
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("board", help="single open-board-0.1 .obf JSON")
    p.add_argument("log", help="timestamped trial JSON")
    p.add_argument("configs", nargs=2, metavar="CONFIG", help="two scan configuration JSON files")
    p.add_argument("--json", action="store_true", help="include raw inputs, every window and every press")
    p.add_argument("--timing", nargs=2, metavar=("TRIAL", "MS"),
                   help="vary one timestamp at a time within ±MS (1..100), for the named trial")
    args = p.parse_args()
    try:
        report = compare(read_json(args.board), read_json(args.log), [read_json(c) for c in args.configs])
        if args.timing:
            trial, radius_text = args.timing
            require(radius_text.isascii() and radius_text.isdigit() and len(radius_text) <= 3,
                    "timing radius must be an integer in [1, 100]")
            report["timing_sensitivity"] = analyze_timing(report, trial, int(radius_text))
    except InputError as err:
        p.exit(2, f"input error: {err}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else summary(report))


if __name__ == "__main__":
    main()
