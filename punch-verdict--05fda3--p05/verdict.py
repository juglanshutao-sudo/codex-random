#!/usr/bin/env python3
"""Offline review for ordered orienteering control punches."""
import argparse
import csv
from datetime import datetime
import hashlib
import io
import json
from pathlib import Path
import sys

from alignment import Alignment


def require(ok, message):
    if not ok:
        raise ValueError(message)


def label(value, where):
    require(isinstance(value, str) and value.strip() == value and value and value.isprintable(),
            f"{where} 需要非空、无首尾空白的单行字符串")
    return value


def strings(values, where):
    require(isinstance(values, list) and values, f"{where} 需要非空数组")
    names = [label(item, where) for item in values]
    require(len(names) == len(set(names)), f"{where} 有重复值")
    return names


def fields(obj, required, optional, where):
    require(isinstance(obj, dict), f"{where} 需要对象")
    missing = set(required) - obj.keys()
    unknown = obj.keys() - set(required) - set(optional)
    require(not missing and not unknown, f"{where} 缺少字段 {sorted(missing)}，未知字段 {sorted(unknown)}")


def unique_keys(items):
    result = {}
    for key, value in items:
        require(key not in result, f"JSON 字段重复 {key}")
        result[key] = value
    return result


def validate_manifest(manifest):
    fields(manifest, ["event", "courses", "classes", "runs"], [], "清单")
    label(manifest["event"], "赛事")
    for name in ["courses", "classes", "runs"]:
        require(isinstance(manifest[name], dict) and manifest[name], f"{name} 需要非空对象")
    courses = {}
    for name, entries in manifest["courses"].items():
        label(name, "线路名")
        require(isinstance(entries, list) and entries, f"{name} 须有应访点")
        positions = []
        for i, item in enumerate(entries, start=1):
            where = f"{name} 第 {i} 访"
            if isinstance(item, str):
                positions.append({"code": label(item, where), "accepts": [item]})
            else:
                fields(item, ["code", "also", "reason"], [], where)
                code = label(item["code"], where)
                also = strings(item["also"], where)
                require(code not in also, f"{where} 备用码重复主码")
                positions.append({"code": code, "accepts": [code, *also],
                                  "reason": label(item["reason"], where)})
        courses[name] = positions
    for name, candidates in manifest["classes"].items():
        label(name, "组别")
        require(set(strings(candidates, name)) <= courses.keys(), f"{name} 引用了未知线路")
    for name, run in manifest["runs"].items():
        label(name, "卡次")
        fields(run, ["class", "card", "assigned", "coverage"], ["note"], name)
        for field in ["card", "class", "coverage"]:
            label(run[field], f"{name} {field}")
        require(run["class"] in manifest["classes"], f"{name} 找不到组别")
        require(run["coverage"] in ("raw", "filtered"), f"{name} coverage 须为 raw 或 filtered")
        if run["assigned"] is not None:
            label(run["assigned"], f"{name} assigned")
            require(run["assigned"] in manifest["classes"][run["class"]], f"{name} 指派与组别不符")
        if "note" in run:
            label(run["note"], f"{name} note")
    return courses


def load_inputs(course_path, punch_path):
    plan_bytes = course_path.read_bytes()
    punch_bytes = punch_path.read_bytes()
    manifest = json.loads(plan_bytes.decode("utf-8-sig"), object_pairs_hook=unique_keys)
    courses = validate_manifest(manifest)
    punches = {run: [] for run in manifest["runs"]}
    previous_time = {}
    reader = csv.reader(io.StringIO(punch_bytes.decode("utf-8-sig"), newline=""), strict=True)
    header = ["run", "card", "code", "time"]
    require(next(reader, None) == header, "CSV 表头应为 run,card,code,time")
    for row in reader:
        line = reader.line_num
        require(len(row) == 4, f"CSV L{line} 需要四列")
        run, card, code, stamp = [label(value, f"CSV L{line}") for value in row]
        require(run in punches, f"CSV L{line} 找不到卡次 {run}")
        require(card == manifest["runs"][run]["card"], f"CSV L{line} 卡号与 {run} 不符")
        try:
            moment = datetime.fromisoformat(stamp.removesuffix("Z") + "+00:00" if stamp.endswith("Z") else stamp)
        except ValueError as exc:
            raise ValueError(f"CSV L{line} 日期时间无效") from exc
        require(moment.utcoffset() is not None, f"CSV L{line} 时间需含日期、时区")
        require(run not in previous_time or moment >= previous_time[run], f"CSV L{line} 卡次内时间倒退")
        previous_time[run] = moment
        punches[run].append({"line": line, "code": code, "time": stamp})
    hashes = {name: hashlib.sha256(data).hexdigest() for name, data in
              [("manifest_sha256", plan_bytes), ("punches_sha256", punch_bytes)]}
    return manifest, courses, punches, hashes


def make_witness(positions, punches, pairs, rank):
    matched = dict(pairs)
    used = {j: i for i, j in pairs}
    visits = []
    for i, position in enumerate(positions):
        visit = {"position": i + 1, **position}
        if i in matched:
            visit["punch"] = punches[matched[i]]
        else:
            # A row can explain a miss as already spent, or as outside its ordered slot.
            visit["punch"] = None
            visit["same_code_rows"] = [
                {"line": record["line"], "used_at": used[j] + 1 if j in used else None}
                for j, record in enumerate(punches) if record["code"] in position["accepts"]
            ]
        visits.append(visit)
    return {"number": str(rank), "visits": visits,
            "extras": [p for j, p in enumerate(punches) if j not in used]}


def review_run(run_id, run, candidates, courses, punches, focus, rank, certainty=False):
    if focus:
        require(focus in candidates, f"线路 {focus} 不属于此卡次组别")
    codes = [p["code"] for p in punches]
    routes = {}
    for key in candidates:
        positions = courses[key]
        require((len(positions) + 1) * (len(codes) + 1) <= 1_000_000,
                f"{run_id}/{key} 超过单路线 100 万对齐格上限")
        model = Alignment([p["accepts"] for p in positions], codes)
        candidate = {"required": len(positions), "matched": model.best, "missing": len(positions) - model.best,
                     "explanation_count": str(model.count)}
        if focus is None or key == focus:
            if certainty:
                visits, uses = model.participation()
                def describe(count):
                    return {"used_in": str(count), "of": str(model.count),
                            "status": "always" if count == model.count else "never" if count == 0 else "sometimes"}
                candidate["certainty"] = {
                    "visits": [dict(position=i+1, **describe(n)) for i,n in enumerate(visits)],
                    "punches": [dict(line=p["line"], **describe(n)) for p,n in zip(punches,uses)]}
            candidate["witness"] = make_witness(positions, punches, model.witness(rank), rank)
        routes[key] = candidate
    minimum = min(r["missing"] for r in routes.values())
    closest = [key for key in candidates if routes[key]["missing"] == minimum]
    complete = [key for key in candidates if routes[key]["missing"] == 0]
    assigned = run["assigned"]
    if run["coverage"] == "filtered":
        decision = "source_incomplete"
    elif not punches:
        decision = "no_punch_evidence"
    elif assigned is None:
        decision = "allocation_review"
    elif routes[assigned]["missing"] == 0:
        decision = "assigned_sequence_complete"
    else:
        decision = "assigned_sequence_incomplete"
    return {"run": run_id, **run, "decision": decision, "complete_routes": complete,
            "fewest_missing_routes": closest, "punches": punches, "routes": routes}


DECISIONS = {
    "assigned_sequence_complete": "指派线路顺序完整",
    "assigned_sequence_incomplete": "指派线路缺访",
    "allocation_review": "待确认线路指派",
    "source_incomplete": "下载已筛选，待取得完整记录",
    "no_punch_evidence": "此卡次没有打卡行，待核对读卡来源",
}


def render(report):
    lines = [f"错打复核台  /  {report['event']}"]
    for run in report["runs"]:
        assigned = run["assigned"] or "未指派"
        lines.extend(["", f"{run['run']}  卡 {run['card']}  {run['class']}  指派 {assigned}",
                      f"  {DECISIONS[run['decision']]}",
                      f"  顺序完整线路：{'、'.join(run['complete_routes']) or '无'}；"
                      f"缺访数最少线路：{'、'.join(run['fewest_missing_routes'])}"])
        if run.get("note"):
            lines.append(f"  裁判附注：{run['note']}")
        for name, route in run["routes"].items():
            lines.append(f"  [{name}] {route['matched']}/{route['required']} 访"
                         f"  缺 {route['missing']}  最优对应 {route['explanation_count']} 种")
            if "witness" not in route:
                continue
            if "certainty" in route:
                for entry in route["certainty"]["punches"]:
                    lines.append(f"    L{entry['line']} 在 {entry['of']} 个最优解释中被使用 {entry['used_in']} 次")
            witness = route["witness"]
            lines.append(f"    对应 #{witness['number']}")
            for visit in witness["visits"]:
                punch = visit["punch"]
                prefix = f"      {visit['position']:02d}  应访 {visit['code']}"
                if punch:
                    lines.append(f"{prefix} ← L{punch['line']}  实打 {punch['code']}  {punch['time']}")
                else:
                    related = [f"L{p['line']} 已用于第 {p['used_at']} 访" if p["used_at"] else
                               f"L{p['line']} 在可插入次序外" for p in visit["same_code_rows"]]
                    lines.append(f"{prefix}  缺访（{'，'.join(related) or '此卡次无符合站码'}）")
                if "reason" in visit:
                    lines.append(f"          可用站码 {','.join(visit['accepts'])}，依据：{visit['reason']}")
            extras = [f"L{p['line']}={p['code']}" for p in witness["extras"]]
            lines.append(f"      额外实打：{'、'.join(extras) or '无'}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="按原始电子卡顺序复核定向越野应访点")
    parser.add_argument("manifest", type=Path, help="赛事、赛道、组别及卡次 JSON")
    parser.add_argument("punches", type=Path, help="原始控制点 CSV")
    parser.add_argument("--run", help="选择卡次")
    parser.add_argument("--route", help="选择逐孔见证的线路，同时保留组内判定摘要")
    parser.add_argument("--witness", type=int, default=1, help="选取该线路最优对应序号（从 1 起）")
    parser.add_argument("--json", action="store_true", help="输出完整来源、逐行证据和判读代码")
    parser.add_argument("--certainty", action="store_true", help="统计每条原始打卡与每个应访点跨全部最优解释的使用次数")
    args = parser.parse_args(argv)
    try:
        if args.run is not None:
            label(args.run, "--run")
        if args.route is not None:
            label(args.route, "--route")
        require(not args.route or args.run, "--route 需要同时指定 --run")
        require(args.witness == 1 or (args.route and args.run), "切换见证需同时指定 --run 与 --route")
        manifest, courses, punches, hashes = load_inputs(args.manifest, args.punches)
        if args.run:
            require(args.run in manifest["runs"], f"未知卡次 {args.run}")
        reports = [review_run(name, run, manifest["classes"][run["class"]], courses,
                              punches[name], args.route, args.witness, args.certainty)
                   for name, run in manifest["runs"].items() if not args.run or args.run == name]
        report = {"format": "punch-verdict/1", "event": manifest["event"], **hashes, "runs": reports}
        print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else render(report))
        return 0
    except (OSError, ValueError, csv.Error) as exc:
        print(f"输入错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
