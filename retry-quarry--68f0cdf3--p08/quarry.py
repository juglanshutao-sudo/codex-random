"""Reconstruct observed JUnit execution evidence. Only Python stdlib is needed."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, asdict
import json
import os
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET


FAILED = {"failure", "error"}
RECOVERED = {"flakyFailure": "failure", "flakyError": "error"}
EXHAUSTED = {"rerunFailure": "failure", "rerunError": "error"}
METRICS = ("flaky", "persistent", "single-failure", "missing", "ambiguous", "skipped")


@dataclass(frozen=True, order=True)
class Identity:
    scope: str
    suite: tuple
    xml_namespace: str
    classname: str
    file: str
    name: str


def qname(tag):
    uri, _, local = tag.rpartition("}")
    return uri.lstrip("{"), local


def status_attributes(case, tags, conflicts):
    """GoogleTest completed includes both passing and failing executions."""
    attrs = {key: case.attrib[key] for key in ("status", "result") if key in case.attrib}
    status = attrs.get("status", "").lower()
    result = attrs.get("result", "").lower()
    unrun = {"notrun", "disabled", "suppressed", "skipped"}
    if "status" in attrs and status not in unrun | {"run"}:
        conflicts.append(f"unknown status: {attrs['status']}")
    if "result" in attrs and result not in unrun | {"completed"}:
        conflicts.append(f"unknown result: {attrs['result']}")
    skipped = status in unrun or result in unrun
    if (status in unrun and result == "completed") or (status == "run" and result in unrun - {"skipped"}):
        conflicts.append("status and result disagree on execution")
    if skipped and any(tag != "skipped" for tag in tags):
        conflicts.append("unexecuted or skipped attributes with failure evidence")
    if result == "completed" and "skipped" in tags:
        conflicts.append("completed result with skipped marker")
    return attrs, skipped


def evidence(case):
    """Only infer successful final retry from the explicit Surefire family."""
    namespace = qname(case.tag)[0]
    markers = []
    conflicts = []
    for child in case:
        uri, tag = qname(child.tag)
        if tag not in FAILED | RECOVERED.keys() | EXHAUSTED.keys() | {"skipped"}:
            continue
        if uri != namespace:
            conflicts.append(f"foreign outcome namespace: {uri}")
        markers.append({"tag": tag, "message": child.get("message", "")[:300],
                        "type": child.get("type", "")[:160]})
    tags = [m["tag"] for m in markers]
    attrs, skipped = status_attributes(case, tags, conflicts)
    base = [t for t in tags if t in FAILED]
    # GoogleTest writes one failure element per failed assertion in a completed test.
    if (attrs.get("status") == "run" and attrs.get("result") == "completed"
            and base and all(tag == "failure" for tag in tags)):
        base = ["failure"]
    flaky = [RECOVERED[t] for t in tags if t in RECOVERED]
    reruns = [EXHAUSTED[t] for t in tags if t in EXHAUSTED]
    if not case.get("name", "").strip():
        conflicts.append("missing test name")
    if "skipped" in tags and tags != ["skipped"]:
        conflicts.append("skip combined with another outcome")
    if len(base) > 1 or (flaky and (base or reruns)) or (reruns and (not base or tags[0] not in FAILED)):
        conflicts.append("contradictory retry or failure markers")
    if conflicts:
        attempts = []
    elif skipped or "skipped" in tags:
        attempts = ["skipped"]
    elif flaky:
        attempts = flaky + ["pass"]
    elif base:
        attempts = base + reruns
    else:
        attempts = ["pass"]
    row = {"attempts": attempts, "markers": markers, "conflicts": conflicts}
    if attrs:
        row["attributes"] = attrs
    return row


def records(path, scope, source):
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        raise ValueError(f"{source}: {exc}") from exc
    if qname(root.tag)[1] not in {"testsuite", "testsuites"}:
        raise ValueError(f"{source}: expected testsuite or testsuites root")
    stack = [(root, ())]
    index = 0
    while stack:
        node, suites = stack.pop()
        uri, kind = qname(node.tag)
        if kind == "testcase":
            index += 1
            case_id = Identity(scope, suites, uri, node.get("classname", ""),
                               node.get("file", ""), node.get("name", ""))
            yield case_id, {"path": source, "case": index, **evidence(node)}
        else:
            if kind == "testsuite" or node.get("name"):
                suites = suites + ((uri, node.get("name", "")),)
            stack.extend((child, suites) for child in reversed(node)
                         if qname(child.tag)[1] in {"testsuites", "testsuite", "testcase"})


def aggregate_run(rows):
    if not rows:
        return {"state": "missing", "records": []}
    if len(rows) > 1 or rows[0]["conflicts"]:
        return {"state": "ambiguous", "records": rows}
    attempts = rows[0]["attempts"]
    if attempts[-1] == "pass" and len(attempts) > 1:
        state = "recovered"
    elif attempts[-1] in FAILED:
        state = "failed"
    else:
        state = attempts[-1]
    return {"state": state, "records": rows}


def summarize(cells):
    counts = Counter(cell["state"] for cell in cells)
    failed_attempts = sum(sum(a in FAILED for a in cell["records"][0]["attempts"])
                          for cell in cells if cell["state"] == "failed")
    flags = {s for s in ("missing", "ambiguous", "skipped") if counts[s]}
    if counts["recovered"] or (counts["pass"] and counts["failed"]):
        flags.add("flaky")
    elif failed_attempts:
        flags.add("persistent" if failed_attempts >= 2 else "single-failure")
    return sorted(flags)


def nonempty(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def analyze(manifest_path, thresholds):
    with manifest_path.open(encoding="utf-8") as stream:
        manifest = json.load(stream)
    runs = manifest.get("runs") if isinstance(manifest, dict) else None
    if not isinstance(runs, list) or not runs:
        raise ValueError("manifest needs a non-empty runs array")
    scope_runs = defaultdict(set)
    run_ids = []
    seen_files = set()
    history = defaultdict(dict)
    inputs = {manifest_path.resolve()}
    for run in runs:
        if not isinstance(run, dict):
            raise ValueError("run must be an object")
        run_id = nonempty(run.get("id"), "run.id")
        if run_id in run_ids:
            raise ValueError(f"duplicate run id: {run_id}")
        run_ids.append(run_id)
        reports = run.get("reports")
        if not isinstance(reports, list) or not reports:
            raise ValueError(f"{run_id}: reports must be a non-empty array")
        for report in reports:
            if not isinstance(report, dict):
                raise ValueError(f"{run_id}: report must be an object")
            scope = nonempty(report.get("scope"), "scope")
            scope_runs[scope].add(run_id)
            source = nonempty(report.get("path"), "path")
            path = (manifest_path.parent / source).resolve()
            if path in seen_files:
                raise ValueError(f"{run_id}: report path already used: {source}")
            seen_files.add(path)
            inputs.add(path)
            for key, row in records(path, scope, source):
                history[key].setdefault(run_id, []).append(row)
    if not history:
        raise ValueError("no testcase records across the selected runs")
    counts = dict.fromkeys(METRICS, 0)
    tests = []
    for key, by_run in sorted(history.items()):
        cells = [aggregate_run(by_run.get(r, [])) if r in scope_runs[key.scope]
                 else {"state": "unobserved", "records": []} for r in run_ids]
        flags = summarize(cells)
        for flag in flags:
            counts[flag] += 1
        tests.append({"identity": asdict(key), "flags": flags, "runs": dict(zip(run_ids, cells))})
    violations = sorted(k for k, v in thresholds.items() if counts[k] > v)
    return {"schema": 1, "run_order": run_ids, "counts": counts, "tests": tests,
            "gate": {"limits": thresholds, "violations": violations}}, inputs


SYMBOLS = {"pass": "+", "failed": "F", "recovered": "R", "skipped": "S",
           "ambiguous": "?", "missing": "-", "unobserved": "."}
LABELS = {"flaky": "成败混合", "persistent": "持续失败", "single-failure": "单次失败",
          "ambiguous": "歧义", "missing": "缺测", "skipped": "跳过"}


def display(value):
    return json.dumps(str(value), ensure_ascii=False)[1:-1].replace("\x7f", r"\u007f")


def render(data):
    lines = ["重试采石场  /  JUnit 运行轨迹",
             "运行顺序  " + " → ".join(display(r) for r in data["run_order"]),
             "+ 通过  F 失败  R 重试恢复  S 跳过  - 缺测  ? 歧义  . 范围未采集", ""]
    for test in data["tests"]:
        key = test["identity"]
        parts = [key["scope"]]
        parts.extend((f"{{{ns}}}" if ns else "") + name for ns, name in key["suite"])
        if key["xml_namespace"]:
            parts.append("{" + key["xml_namespace"] + "}")
        parts.extend([key["classname"], key["name"]])
        label = " / ".join(display(p) for p in parts if p)
        if key["file"]:
            label += " [" + display(key["file"]) + "]"
        track = " ".join(SYMBOLS[c["state"]] for c in test["runs"].values())
        issues = "、".join(LABELS[f] for f in test["flags"])
        lines.append(f"{track}  {label}  {issues}".rstrip())
        for run_id, cell in test["runs"].items():
            if cell["state"] not in ("ambiguous", "recovered", "failed"):
                continue
            for r in cell["records"]:
                attempts = " → ".join(r["attempts"]) or "?"
                notes = "; ".join(r["conflicts"] or [m["message"] or m["type"] for m in r["markers"]])
                lines.append(f"   {display(run_id)}  {display(r['path'])}#{r['case']}  "
                             f"{attempts}  {display(notes)}".rstrip())
    lines.extend(["", f"身份总数 {len(data['tests'])}   " +
                  "  ".join(f"{LABELS[k]} {v}" for k, v in data["counts"].items())])
    limits = data["gate"]["limits"]
    violations = data["gate"]["violations"]
    gate = "超限 " + ", ".join(f"{k}={data['counts'][k]} > {limits[k]}" for k in violations)
    lines.append("门禁  " + (gate if violations else ("已通过" if limits else "仅报告")))
    return "\n".join(lines) + "\n"


def write_json(stream, data):
    json.dump(data, stream, ensure_ascii=False, indent=2)
    stream.write("\n")


def safe_write(path, data, inputs):
    dest = path.resolve()
    if dest in inputs:
        raise ValueError(f"output would overwrite input: {path}")
    temp = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=dest.parent, delete=False) as f:
            temp = Path(f.name)
            write_json(f, data)
        os.replace(temp, dest)
    finally:
        if temp:
            temp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="按时间顺序分析 JUnit 报告与 Surefire 重试记录")
    parser.add_argument("manifest", type=Path, help="JSON 清单，示例见 examples/history.json")
    parser.add_argument("--json", type=Path, metavar="FILE", help="原子保存 JSON 报告，- 输出到标准输出")
    parser.add_argument("--limit", action="append", default=[], metavar="METRIC=N",
                        help="可重复；各类测试身份数上限：" + ", ".join(METRICS))
    args = parser.parse_args(argv)
    try:
        limits = {}
        for rule in args.limit:
            key, _, raw = rule.partition("=")
            if key not in METRICS or not raw.isascii() or not raw.isdecimal() or key in limits:
                raise ValueError(f"invalid or duplicate limit: {rule}")
            limits[key] = int(raw)
        data, inputs = analyze(args.manifest, limits)
        if args.json:
            if str(args.json) == "-":
                write_json(sys.stdout, data)
            else:
                safe_write(args.json, data, inputs)
        if str(args.json) != "-":
            sys.stdout.write(render(data))
        return int(bool(data["gate"]["violations"]))
    except (ValueError, OSError, LookupError) as exc:
        print("输入或输出错误  " + display(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
