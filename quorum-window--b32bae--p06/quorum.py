#!/usr/bin/env python3
"""会前合时 · inspect local busy-time snapshots and audit a meeting proposal."""
import argparse
import json
import os
import re
from pathlib import Path
import tempfile

from snapshots import alias, require, snapshot, utc_cli
from timeline import Fact, blocked, epoch, evaluate, stamp, timeline

FORMAT = "quorum-window/1"
POLICIES = ("strict", "lenient")
NAMES = {"strict": "严格", "lenient": "宽松", "busy": "硬忙", "tentative": "暂定",
         "free": "显式空闲", "covered": "完整覆盖内空闲", "unknown": "覆盖未知"}


def load_json(path):
    def unique_fields(items):
        obj = {}
        for k, v in items:
            require(k not in obj, "JSON 字段重复")
            obj[k] = v
        return obj
    with Path(path).open(encoding="utf-8") as stream:
        data = json.load(stream, object_pairs_hook=unique_fields)
    require(isinstance(data, dict), "需要 JSON 对象")
    return data


def plan(manifest):
    data = load_json(manifest)
    a, b = utc_cli(data.get("start")), utc_cli(data.get("end"))
    require(a < b, "会期结束须晚于开始")
    minutes = data.get("minutes")
    require(type(minutes) is int and minutes > 0, "minutes 需要正整数")
    people = data.get("people")
    require(isinstance(people, dict) and people, "people 需要至少一个必到者代号")
    sources, facts, owners = [], [], {}
    receipts, file_owners = {}, {}
    for person, specs in people.items():
        alias(person)
        require(isinstance(specs, list), "每位必到者使用快照片段数组")
        for i, spec in enumerate(specs, 1):
            ident = f"{person}-{i}"
            require(isinstance(spec, dict) and isinstance(spec.get("file"), str), ident+" 缺少文件名")
            try:
                raw = (Path(manifest).parent / spec["file"]).read_bytes()
                items, records, owner = snapshot(raw, person, ident, spec)
            except OSError as e:
                raise ValueError(ident+" 无法读取 ICS，请核对路径或权限") from e
            except ValueError as e:
                raise ValueError(ident+" "+str(e)) from e
            require(person not in owners or owners[person] == owner, ident+" 与同一代号其他片段主体不一致")
            require(owner not in [v for k, v in owners.items() if k != person], ident+" 主体已分配到另一个代号")
            digest = records[0]["sha256"]
            require(file_owners.setdefault(digest, person) == person, ident+" 同一原件不能绑定多个代号")
            if "binding" in records[0]:
                reference = records[0]["binding"]["reference"]
                require(receipts.setdefault(reference, owner) == owner, ident+" 同一来源凭据指定了不同主体")
            owners[person] = owner
            sources.extend(records)
            facts.extend(items)
    rows = timeline(a, b, people, facts)
    return {"format": FORMAT, "timezone": "UTC", "start": stamp(a), "end": stamp(b),
            "minutes": minutes, "people": list(people), "sources": sources, "timeline": rows,
            "policies": {p: evaluate(rows, minutes*60, p) for p in POLICIES}}


def read_report(path):
    report = load_json(path)
    require(report.get("format") == FORMAT and report.get("timezone") == "UTC", "需要 quorum-window/1 UTC 报告")
    start, end = utc_cli(report.get("start")), utc_cli(report.get("end"))
    people, minutes = report.get("people"), report.get("minutes")
    require(start < end and type(minutes) is int and minutes > 0, "报告会期或时长损坏")
    require(isinstance(people, list) and people and len(set(people)) == len(people), "报告必到者损坏")
    for person in people:
        alias(person)
    facts = []
    refs = set()
    receipts, file_owners = {}, {}
    for source in report["sources"]:
        p, ref = source["person"], source["ref"]
        left, right = utc_cli(source["start"]), utc_cli(source["end"])
        require(p in people and ref not in refs and source["complete"] is True and left < right, "报告覆盖记录损坏")
        digest = source["sha256"]
        require(isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest)
                and file_owners.setdefault(digest, p) == p, "报告原件散列或绑定损坏")
        if source["method"] == "LOCAL-PUBLISH":
            binding = source.get("binding")
            require(isinstance(binding, dict) and binding.get("profile") == "busy-veil"
                    and binding.get("sha256") == digest and binding.get("person") == p
                    and source["coverage_source"] == "DTSTART/DTEND", "报告的本地交接依据损坏")
            receipt = alias(binding.get("reference"))
            require(receipts.setdefault(receipt, p) == p, "报告来源凭据重复绑定")
        else:
            require(source["method"] in {"PUBLISH", "REPLY"} and "binding" not in source, "报告来源角色有误")
        refs.add(ref)
        facts.append(Fact(p, "covered", ref, left, right))
        for item in source["periods"]:
            a, b = utc_cli(item["start"]), utc_cli(item["end"])
            require(left <= a < b <= right and item["ref"] not in refs, "报告原始期间损坏")
            refs.add(item["ref"])
            kind = {"BUSY":"busy", "BUSY-UNAVAILABLE":"busy", "BUSY-TENTATIVE":"tentative", "FREE":"free"}[item["fbtype"]]
            facts.append(Fact(p, kind, item["ref"], a, b))
    rows = timeline(start, end, people, facts)
    policies = {p: evaluate(rows, minutes*60, p) for p in POLICIES}
    require(report.get("timeline") == rows and report.get("policies") == policies, "报告与来源证据不一致，请从清单重新生成")
    return report


def explain(report, start, policy):
    left = utc_cli(start)
    right = left + report["minutes"]*60
    require(epoch(report["start"]) <= left and right <= epoch(report["end"]), "候选会议超出所查会期，请调整起点或重新指定会期")
    rows, blockers = [], set()
    for row in report["timeline"]:
        a, b = max(left, epoch(row["start"])), min(right, epoch(row["end"]))
        if a < b:
            excluded = [p for p, v in row["people"].items() if blocked(v, policy)]
            blockers.update(excluded)
            rows.append({"start": stamp(a), "end": stamp(b), "seconds": b-a,
                         "people": row["people"], "blockers": excluded})
    return {"policy": policy, "start": start, "end": stamp(right), "minutes": report["minutes"],
            "available": not blockers, "blockers": sorted(blockers), "segments": rows}


def _source_versions(report):
    by_person = {p: [] for p in report["people"]}
    for s in report["sources"]:
        # A file may be re-ordered in a new manifest; derive identity from its
        # bytes, component coverage and declaration, not its positional label.
        info = {k: s[k] for k in ("sha256","method","coverage_source","start","end")}
        if "binding" in s:
            info["reference"] = s["binding"]["reference"]
        by_person[s["person"]].append(info)
    for sources in by_person.values():
        sources.sort(key=lambda item: json.dumps(item, sort_keys=True))
    return by_person


def compare(old, new, start, policy):
    require(set(old["people"]) == set(new["people"]), "前后清单的必到者代号集合须一致")
    require(old["minutes"] == new["minutes"], "前后报告会长不同，请以同一会长重算")
    before = explain(old, start, policy)
    after = explain(new, start, policy)
    old_rows, new_rows = before["segments"], after["segments"]
    changes = []
    i = j = 0
    # Both partitions span the same candidate. Advance at whichever edge
    # comes first to preserve even a one-second change.
    while i < len(old_rows) and j < len(new_rows):
        a, b = old_rows[i], new_rows[j]
        left, right = max(a["start"], b["start"]), min(a["end"], b["end"])
        people = {p: {"before": a["people"][p], "after": b["people"][p]}
                  for p in old["people"] if a["people"][p]["state"] != b["people"][p]["state"]}
        if people:
            changes.append({"start": left, "end": right, "seconds": epoch(right)-epoch(left),
                            "people": people, "blocked_before": a["blockers"], "blocked_after": b["blockers"]})
        i += a["end"] == right
        j += b["end"] == right
    old_sources, new_sources = _source_versions(old), _source_versions(new)
    revisions = {p: {"before": old_sources[p], "after": new_sources[p]}
                 for p in old["people"] if old_sources[p] != new_sources[p]}
    next_start = None
    for w in new["policies"][policy]["windows"]:
        choices = w["start_range_inclusive"]
        if choices and choices[1] >= start:
            next_start = max(start, choices[0])
            break
    return {"policy": policy, "start": start, "end": after["end"], "minutes": new["minutes"],
            "available_before": before["available"], "available_after": after["available"],
            "blockers_before": before["blockers"], "blockers_after": after["blockers"],
            "next_start_at_or_after_proposal": next_start, "state_changes": changes, "source_changes": revisions}


def render(report):
    print(f"会前合时   {report['start']} → {report['end']}   {report['minutes']} 分钟")
    print("必到者    " + " / ".join(report["people"]))
    for key, policy in report["policies"].items():
        print(f"\n{NAMES[key]}   被阻 {policy['blocked_seconds']/60:g} 分钟   空档过短 {policy['short_free_seconds']/60:g} 分钟")
        if not policy["windows"]:
            print("  全会期无共同空档")
        for w in policy["windows"]:
            interval = w["start_range_inclusive"]
            msg = "起点可取 " + " 至 ".join(interval) if interval else "空档过短"
            print(f"  {w['start']} — {w['end']}   {w['seconds']/60:g} 分钟   {msg}")
        for cut in policy["excluded"]:
            print(f"  被阻 {cut['start']} — {cut['end']}   {cut['seconds']/60:g} 分钟   {' / '.join(cut['blockers'])}")


def save(path, data):
    # Publish only a complete file; an existing report is preserved.
    dest = Path(path)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False, mode="w", encoding="utf-8") as out:
        temp = Path(out.name)
    try:
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        os.link(temp, dest)
    except FileExistsError as e:
        raise ValueError("输出已存在，请选新报告文件名") from e
    finally:
        temp.unlink(missing_ok=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    run = commands.add_parser("plan", help="导入清单，计算两种策略")
    run.add_argument("manifest", type=Path)
    run.add_argument("--save", type=Path, metavar="REPORT")
    show = commands.add_parser("show", help="重开保存的报告")
    show.add_argument("report")
    check = commands.add_parser("explain", help="查询候选起点，输出逐人逐段证据")
    check.add_argument("report")
    check.add_argument("start", help="UTC 起点，如 2026-12-03T09:40:00Z")
    check.add_argument("--policy", choices=POLICIES, default="strict")
    diff = commands.add_parser("compare", help="复核排期更新对既有提议的影响")
    diff.add_argument("old_report")
    diff.add_argument("new_report")
    diff.add_argument("start", help="原提议的 UTC 起点")
    diff.add_argument("--policy", choices=POLICIES, default="strict")
    args = cli.parse_args()
    try:
        if args.action == "plan":
            report = plan(args.manifest)
            if args.save:
                save(args.save, report)
            render(report)
        elif args.action == "show":
            render(read_report(args.report))
        elif args.action == "compare":
            result = compare(read_report(args.old_report), read_report(args.new_report), args.start, args.policy)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            result = explain(read_report(args.report), args.start, args.policy)
            print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as e:
        cli.exit(2, f"输入错误 · {e}\n")


if __name__ == "__main__":
    main()
