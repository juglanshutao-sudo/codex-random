#!/usr/bin/env python3
"""Audit paths from one GEDCOM 7 individual to repeated ancestors."""
import argparse
from collections import defaultdict
from dataclasses import asdict, dataclass, field
import hashlib
import json
from pathlib import Path
import sys

from ged_reader import DataError, read


POLICIES = {
    "birth-or-unspecified": "BIRTH 与无 PEDI 的家庭（排除明确收养事件的无类型链接）",
    "birth": "仅明确标为 BIRTH 的家庭",
    "all": "全部记录的家庭类型",
}


@dataclass(frozen=True)
class Step:
    child: str
    family: str
    role: str
    parent: str
    pedigree: str
    status: str
    famc_line: int
    role_line: int


class CycleError(DataError):
    pass


def resolution(ref, policy):
    if ref.family == "@VOID@":
        return "未知家庭指针"
    if ref.status not in ("PROVEN", "UNSPECIFIED"):
        return f"亲属链接状态 {ref.status}"
    if policy == "birth" and ref.pedigree != "BIRTH":
        return "家庭类型不在选择范围"
    if policy == "birth-or-unspecified" and (
        ref.pedigree not in ("BIRTH", "UNSPECIFIED")
        or (ref.pedigree == "UNSPECIFIED" and ref.adoption_roles)
    ):
        return "家庭类型或收养事件不在选择范围"
    return ""


def select_edges(tree, child, policy):
    edges, log = [], []
    for ref in tree.links.get(child, []):
        skip = resolution(ref, policy)
        issues, roles = [], []
        if ref.family != "@VOID@" and child not in tree.children[ref.family] and ref.status != "DISPROVEN":
            issues.append("缺少 FAM.CHIL 反向记录")
        if not skip:
            for role, parent, line in tree.parents[ref.family]:
                adoptive = ref.pedigree in ("ADOPTED", "UNSPECIFIED") and ref.adoption_roles
                if adoptive and not set(ref.adoption_roles).intersection((role, "BOTH", "UNSPECIFIED")):
                    issues.append(f"{role} 未列为此次收养者")
                    continue
                if parent == "@VOID@":
                    issues.append(f"{role} 指针为空")
                    continue
                if ref.family not in tree.spouse_families.get(parent, ()):
                    issues.append(f"{role} L{line} → {parent} 缺少 INDI.FAMS {ref.family} 反向记录")
                edges.append(Step(child, ref.family, role, parent, ref.pedigree, ref.status, ref.line, line))
                roles.append(role)
            if not roles:
                issues.append("没有可追踪的家庭成员")
        log.append({"child": child, **asdict(ref), "included_roles": roles,
                    "excluded_reason": skip, "notes": issues})
    for family, line in tree.child_only.get(child, []):
        log.append({"child": child, "family": family, "line": line, "pedigree": "UNSPECIFIED",
                    "status": "UNSPECIFIED", "phrase": "", "adoption_roles": (),
                    "included_roles": [], "excluded_reason": "仅 FAM.CHIL，缺少 INDI.FAMC", "notes": []})
    return edges, log


def reachable_graph(tree, root, policy):
    """Iterative DFS; a back-edge closes a cycle, revisiting a finished node is fine."""
    graph, logs, active, done = {}, {}, {root: 0}, set()
    graph[root], logs[root] = select_edges(tree, root, policy)
    stack = [(root, iter(graph[root]))]
    arrivals = []
    while stack:
        child, iterator = stack[-1]
        edge = next(iterator, None)
        if edge is None:
            done.add(child)
            del active[child]
            stack.pop()
            if arrivals:
                arrivals.pop()
        elif edge.parent in active:
            cycle = [*arrivals[active[edge.parent]:], edge]
            witness = cycle[0].child + "".join(
                f" → {s.family}.{s.role}[L{s.famc_line}/L{s.role_line}] → {s.parent}" for s in cycle)
            raise CycleError(f"所选家庭路径出现环，无法给出可信计数：{witness}")
        elif edge.parent not in done:
            active[edge.parent] = len(stack)
            graph[edge.parent], logs[edge.parent] = select_edges(tree, edge.parent, policy)
            stack.append((edge.parent, iter(graph[edge.parent])))
            arrivals.append(edge)
    return graph, logs


@dataclass
class Count:
    slots: int = 0
    samples: list = field(default_factory=list)


def check_query(tree, root, depth):
    if root not in tree.names:
        raise DataError(f"找不到起始人物 {root}；用 list 查看可选 ID")
    if not 0 <= depth <= 128:
        raise DataError("深度须在 0 到 128 之间")


def numbered_route(tree, root, target, generation, ordinal, policy):
    """Unrank a path by counting suffixes of exact length ending at the target."""
    check_query(tree, root, generation)
    if target not in tree.names:
        raise DataError(f"找不到目标人物 {target}")
    if ordinal < 1:
        raise DataError("路线序号从 1 开始")
    graph, logs = reachable_graph(tree, root, policy)
    predecessors = defaultdict(list)
    for child, edges in graph.items():
        for edge in edges:
            predecessors[edge.parent].append(child)
    ways = [{target: 1}]
    for _ in range(generation):
        counts = defaultdict(int)
        for parent, count in ways[-1].items():
            for child in predecessors[parent]:
                counts[child] += count
        ways.append(counts)
    total = ways[generation].get(root, 0)
    if ordinal > total:
        raise DataError(f"第 {generation} 代到 {target} 共 {total} 条路线，序号 {ordinal} 超出范围")
    path, cursor, remaining = [], root, ordinal
    for length in range(generation, 0, -1):
        for step in graph[cursor]:
            size = ways[length - 1].get(step.parent, 0)
            if remaining > size:
                remaining -= size
            else:
                path.append(asdict(step))
                cursor = step.parent
                break
    return {"root": {"id": root, "name": tree.names[root]},
            "target": {"id": target, "name": tree.names[target]}, "generation": generation,
            "ordinal": ordinal, "total": total, "policy": policy, "path": path,
            "family_links": [next(ref for ref in logs[step["child"]] if ref["line"] == step["famc_line"])
                             for step in path]}


def audit(tree, root, depth, policy):
    check_query(tree, root, depth)
    graph, logs = reachable_graph(tree, root, policy)
    current = {root: Count(1, [()])}
    history, rows, expanded = defaultdict(dict), [], {}
    for generation in range(1, depth + 1):
        upcoming = defaultdict(Count)
        for child, count in current.items():
            expanded[child] = True
            for edge in graph[child]:
                arrival = upcoming[edge.parent]
                arrival.slots += count.slots
                for sample in count.samples[:2 - len(arrival.samples)]:
                    arrival.samples.append(sample + (edge,))
        slots = sum(x.slots for x in upcoming.values())
        rows.append({"generation": generation, "known_slots": slots,
                     "unique_people": len(upcoming), "extra_slots": slots - len(upcoming)})
        for person, count in upcoming.items():
            history[person][generation] = count
        current = upcoming

    duplicates = []
    for person, counts in history.items():
        total = sum(c.slots for c in counts.values())
        if total < 2:
            continue
        first, last = min(counts), max(counts)
        paths = ([counts[first].samples[0], counts[last].samples[0]]
                 if first != last else counts[first].samples)
        duplicates.append({"id": person, "name": tree.names[person], "slots": total,
                           "by_generation": [{"generation": g, "slots": c.slots} for g, c in counts.items()],
                           "paths": [[asdict(step) for step in path] for path in paths]})
    duplicates.sort(key=lambda item: (-item["slots"], item["id"]))
    return {"root": {"id": root, "name": tree.names[root]}, "depth": depth, "policy": policy,
            "generations": rows, "duplicates": duplicates,
            "family_links": [item for child in expanded for item in logs[child]]}


def format_path(root, path):
    return root + "".join(
        f" → {s['family']}.{s['role']}[{s['pedigree']}, L{s['famc_line']}/L{s['role_line']}] → {s['parent']}"
        for s in path)


def render(report):
    root = report["root"]
    lines = [f"起始人物  {root['name']}  {root['id']}",
             f"来源  GEDCOM {report['gedcom_version']}  SHA-256 {report['source_sha256']}",
             f"关系范围  {POLICIES[report['policy']]}；跳过有异议、已否定及未知状态枚举的链接。",
             "", "代数  已知路径位置  唯一人物  同代多出位置"]
    for r in report["generations"]:
        lines.append(f"{r['generation']:>4}  {r['known_slots']:>12}  {r['unique_people']:>8}  {r['extra_slots']:>12}")
    lines += ["", f"重复祖先  共 {len(report['duplicates'])} 人"]
    for item in report["duplicates"]:
        distribution = "，".join(f"第{x['generation']}代×{x['slots']}" for x in item["by_generation"])
        lines.append(f"{item['name']}  {item['id']} · {item['slots']} 个位置（{distribution}）")
        for i, path in enumerate(item["paths"], 1):
            lines.append(f"  {i}. {format_path(root['id'], path)}")
    lines += ["", "家庭链接审阅（每项保留家庭 ID、关系标签与原文件行号）"]
    for ref in report["family_links"]:
        state = ref["excluded_reason"] or ("计入 " + ("/".join(ref["included_roles"]) or "0 个角色"))
        details = [ref["pedigree"], ref["status"], state, *ref["notes"]]
        if ref["phrase"]:
            details.append(ref["phrase"])
        if ref["adoption_roles"]:
            details.append("收养事件 " + "/".join(ref["adoption_roles"]))
        lines.append(f"L{ref['line']}  {ref['child']} → {ref['family']}  " + " · ".join(details))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="逐代核对 GEDCOM 7 家庭路径与重复祖先。")
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="列出可用人物 ID 与原始姓名")
    listing.add_argument("file", type=Path)
    command = commands.add_parser("report", help="生成路径审阅报告")
    command.add_argument("file", type=Path)
    command.add_argument("root", help="起始人物，如 I1 或 @I1@")
    command.add_argument("--depth", type=int, default=4, help="0–128，默认为 4")
    trace = commands.add_parser("trace", help="按代数和序号定位某位祖先的一条记录路径")
    trace.add_argument("file", type=Path)
    trace.add_argument("root", help="起始人物 ID")
    trace.add_argument("target", help="祖先人物 ID")
    trace.add_argument("--generation", type=int, required=True, help="目标的确切代数，0–128")
    trace.add_argument("--ordinal", type=int, required=True, help="所选代数内的路线序号，从 1 开始")
    for cmd in (command, trace):
        cmd.add_argument("--pedi", choices=POLICIES, default="birth-or-unspecified")
        cmd.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    args = parser.parse_args(argv)
    try:
        data = args.file.read_bytes()
        tree = read(data)
        if args.command == "list":
            for key, name in tree.names.items():
                print(f"{key}\t{name}")
            return 0
        def lookup(key):
            return key if key in tree.names or key.startswith("@") else f"@{key}@"
        root = lookup(args.root)
        if args.command == "trace":
            report = numbered_route(tree, root, lookup(args.target), args.generation, args.ordinal, args.pedi)
        else:
            report = audit(tree, root, args.depth, args.pedi)
        report.update(gedcom_version=tree.version, source_sha256=hashlib.sha256(data).hexdigest())
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        elif args.command == "trace":
            print(f"{report['target']['name']}  {report['target']['id']} · 第 {args.generation} 代"
                  f" · 路线 {args.ordinal} / {report['total']} · {POLICIES[args.pedi]}")
            print(format_path(root, report["path"]))
            for ref in report["family_links"]:
                if ref["notes"]:
                    print(f"L{ref['line']}  {ref['family']}  " + " · ".join(ref["notes"]))
            print(f"来源  GEDCOM {tree.version}  SHA-256 {report['source_sha256']}")
        else:
            print(render(report))
    except (DataError, OSError) as exc:
        print(f"错误 · {exc}", file=sys.stderr)
        return 3 if isinstance(exc, CycleError) else 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
