#!/usr/bin/env python3
"""谱牒年界 — audit a local GEDCOM and explain chronology bounds by source line."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from candidates import analyze_candidates
from bounds import Edge, propagate, trace
from gedread import identities, observations, ordinal, read_records
from relations import family_edges


def audit(text):
    roots = read_records(text)
    pending = []

    def note(code, lines, detail):
        pending.append({"code": code, "lines": list(lines), "detail": detail})

    records = identities(roots, note)
    people, events, domains, low, high, edges = {}, {}, {}, {}, {}, []
    for key, person in records.items():
        if person.tag != "INDI":
            continue
        names = person.sub("NAME")
        people[key] = names[0].text_parts()[0] if names else key
        for tag in ("BIRT", "DEAT"):
            node = key + "." + tag
            lo, hi, claims, domains[node] = observations(person, tag, note)
            events[node] = {"assertions": claims, "record_line": person.line,
                            "observed_lower": ordinal(lo), "observed_upper": ordinal(hi)}
            if lo is not None:
                low[node] = lo
            if hi is not None:
                high[node] = hi
        edges.append(Edge(key + ".BIRT", key + ".DEAT", "life-order", (person.line,)))
    edges.extend(family_edges(records, note))
    edge_ids = {edge: i for i, edge in enumerate(edges)}
    lower, prev = propagate(edges, low)
    upper, nxt = propagate(edges, high, backward=True)
    for node, event in events.items():
        event.update(lower=ordinal(lower.get(node)), upper=ordinal(upper.get(node)),
                     lower_edge=edge_ids[prev[node][1]] if node in prev else None,
                     upper_edge=edge_ids[nxt[node][1]] if node in nxt else None)
    conflicts = []

    def conflict(origin, target, path):
        conflicts.append({"origin": origin, "target": target, "lower": ordinal(low[origin]),
                          "upper": ordinal(high[target]), "day_gap": low[origin] - high[target],
                          "path": [edge_ids[e] for e in path],
                          "scope": "family-model" if any(e.rule == "birth-family" for e in path)
                          else "individual"})

    for target in high:
        if lower.get(target, 0) <= high[target]:
            continue
        origin, path = trace(target, prev)
        conflict(origin, target, path)
        # A stronger ancestor bound should not hide a directly contradictory lifespan.
        birth = target.removesuffix(".DEAT") + ".BIRT"
        if target.endswith(".DEAT") and birth != origin and low.get(birth, 0) > high[target]:
            index = edge_ids[Edge(birth, target, "life-order", (events[target]["record_line"],))]
            conflict(birth, target, [edges[index]])
    conflicts.extend(analyze_candidates(events, domains, edges, conflicts))
    return {"schema": 2, "people": people, "events": events,
            "edges": [asdict(e) for e in edges], "conflicts": conflicts, "pending": pending}


def claim_text(report, node):
    claims = report["events"][node]["assertions"]
    parts = []
    for claim in claims:
        loc = claim["date_line"] or claim["event_line"]
        source_names = [src["source"] + (" " + "/".join(src["pages"]) if src["pages"] else "")
                        for src in claim["sources"]]
        sources = ", ".join(source_names)
        parts.append(f"L{loc} {claim['raw'] or '日期空缺'}" + (f" [{sources}]" if sources else ""))
    return " / ".join(parts) or "无原始日期"


def edge_text(edge):
    label = "出生 ≤ 死亡" if edge["rule"] == "life-order" else "家庭成员出生 ≤ 子女出生"
    return f"{edge['left']} → {edge['right']}  {label}  " + ",".join(f"L{n}" for n in edge["lines"])


def person_text(report, key):
    if key not in report["people"]:
        raise ValueError(f"找不到个人 {key}")
    lines = [f"{key} {report['people'][key]}"]
    for tag in ("BIRT", "DEAT"):
        node = key + "." + tag
        event = report["events"][node]
        lines.append(f"  {tag}  外包界 {event['lower'] or '未知'} … {event['upper'] or '未知'}")
        for candidate in event.get("candidate_windows", []):
            claim = event["assertions"][candidate["claim"]]
            loc = claim["date_line"] or claim["event_line"]
            result = (f"{candidate['lower'] or '未知'} … {candidate['upper'] or '未知'}"
                      if candidate["fits"] else "排除")
            lines.append(f"    候选 L{loc} {claim['raw']}  {result}")
        for direction, label, endpoint in (("lower", "下界", "left"), ("upper", "上界", "right")):
            if event[direction] is None:
                continue
            cur, path = node, []
            while (index := report["events"][cur][direction + "_edge"]) is not None:
                edge = report["edges"][index]
                path.append(edge)
                cur = edge[endpoint]
            lines.append(f"    {label}依据 {cur}  {claim_text(report, cur)}")
            for step in (reversed(path) if direction == "lower" else path):
                lines.append("      " + edge_text(step))
    return "\n".join(lines)


def report_text(report):
    output = [f"谱牒年界  人物 {len(report['people'])} ｜ 冲突见证 {len(report['conflicts'])} ｜ 待核 {len(report['pending'])}"]
    for i, issue in enumerate(report["conflicts"], 1):
        label = "个人年代" if issue["scope"] == "individual" else "出生家庭关系前提"
        if issue.get("kind") == "candidate-exhaustion":
            output.append(f"\n{i}. {label}  候选均不能满足整条顺序约束")
            for step in issue["steps"]:
                if step["edge"] is not None:
                    output.append("  " + edge_text(report["edges"][step["edge"]]))
                key = step["event"]
                output.append(f"  {key}  {claim_text(report, key)}")
                claims = report["events"][key]["assertions"]
                for j in step["excluded"]:
                    c = claims[j]
                    output.append(f"    排除 L{c['date_line'] or c['event_line']} {c['raw']}，"
                                  f"早于所需下界 {step['required']}")
                for w in report["events"][key].get("candidate_windows", []):
                    if w["fits"] or w["claim"] in step["excluded"] or w["late_edge"] is None:
                        continue
                    c = claims[w["claim"]]
                    if w["later_than_successors"]:
                        output.append(f"    排除 L{c['date_line'] or c['event_line']} {c['raw']}，"
                                      f"晚于后继允许的上界 {w['required_upper']}")
                        output.append("      " + edge_text(report["edges"][w["late_edge"]]))
                if step["earliest"]:
                    output.append(f"    仅看前驱，最早可取 {step['earliest']}")
            continue
        output.extend([f"\n{i}. {label}  下界 {issue['lower']} 晚于上界 {issue['upper']}，相差 {issue['day_gap']} 天",
                       f"  下界 {issue['origin']}  {claim_text(report, issue['origin'])}"])
        for index in issue["path"]:
            output.append("  " + edge_text(report["edges"][index]))
        output.append(f"  上界 {issue['target']}  {claim_text(report, issue['target'])}")
    if report["pending"]:
        output.append("\n待核记录")
    for note in report["pending"]:
        where = ", ".join(f"L{n}" for n in note["lines"])
        output.append(f"  {where}  {note['code']}  {note['detail']}")
    return "\n".join(output)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="UTF-8 GEDCOM 文件；- 从标准输入读取")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true", help="输出含完整年代界和证据索引的 JSON")
    mode.add_argument("--person", metavar="@ID@", help="检查某人的上下界及推导路径")
    parser.add_argument("--fail-on-conflict", action="store_true", help="发现冲突时退出码为 1")
    args = parser.parse_args(argv)
    try:
        text = (sys.stdin.buffer.read().decode("utf-8-sig") if args.input == "-"
                else Path(args.input).read_bytes().decode("utf-8-sig"))
        result = audit(text)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.person:
            print(person_text(result, args.person))
        else:
            print(report_text(result))
    except (ValueError, OSError) as error:
        print(f"错误  {error}", file=sys.stderr)
        return 2
    return int(args.fail_on_conflict and bool(result["conflicts"]))


if __name__ == "__main__":
    raise SystemExit(main())
