"""按独立弱连通分量组合 Dung 图的计数、单解与接受性见证。"""
import argparse
import json
import math

from defence import Graph, MAX_ARGUMENTS, display_name, display_set, solve, witness

SEM = {"GR": "grounded", "PR": "preferred", "ST": "stable"}
MODES = ("CE", "SE", "DC", "DS")
TOTAL_LIMIT = 512


def components(graph):
    neighbors = {n: set() for n in graph.nodes}
    for a, b in graph.edges:
        neighbors[a].add(b)
        neighbors[b].add(a)
    seen = set()
    for node in graph.nodes:
        if node in seen:
            continue
        part = {node}
        pending = [node]
        while pending:
            additional = neighbors[pending.pop()] - part
            pending.extend(additional)
            part.update(additional)
        seen.update(part)
        edges = ((n, m) for n in part for m in neighbors[n] if (n, m) in graph.edges)
        yield tuple(sorted(part)), tuple(sorted(edges))


def run_task(graph, task, query, cache):
    mode, sem = task.split("-")
    if mode in ("DC", "DS"):
        if query not in graph.index:
            raise ValueError("DC 和 DS 需要 --query 指定图中论点")
    elif query is not None:
        raise ValueError("CE 和 SE 无需 --query")

    factors = []
    query_part = None
    recomputed = reused = 0
    for key in components(graph):
        nodes, edges = key
        if len(nodes) > MAX_ARGUMENTS:
            raise ValueError(f"弱连通分量有 {len(nodes)} 个论点，单分量上限为 {MAX_ARGUMENTS}")
        if key in cache:
            reused += 1
        else:
            recomputed += 1
            local, _ = solve(Graph(list(nodes), list(edges)))
            cache[key] = local
        if query in nodes:
            query_part = len(factors)
        factors.append(cache[key][SEM[sem]])

    count = math.prod(len(family) for family in factors)
    result = {"task": task, "extension_count": count, "components": len(factors),
              "recomputed_components": recomputed, "reused_components": reused}
    if mode == "CE":
        return result

    choices = [family[0] for family in factors if family]
    if mode == "SE":
        result["exists"] = count != 0
        result["witness"] = sorted(n for part in choices for n in part) if count else None
        return result

    family = factors[query_part]
    positive = [group for group in family if query in group]
    negative = [group for group in family if query not in group]
    outside = math.prod(len(groups) for i, groups in enumerate(factors) if i != query_part)
    pos_count, neg_count = len(positive) * outside, len(negative) * outside
    answer = bool(pos_count) if mode == "DC" else (not neg_count if count else None)
    result.update(argument=query, answer=answer, positive_count=pos_count, negative_count=neg_count,
                  status=("no_extensions" if not count else "all" if pos_count == count
                          else "some" if pos_count else "none"),
                  forall_logical=not neg_count, witness=None)
    # ICCMA's evidence contract: produce a positive DC or a negative DS extension.
    required = positive if mode == "DC" else negative
    if count and required:
        choices[query_part] = required[0]
        group = sorted(n for part in choices for n in part)
        result["witness"] = witness(graph, group, query)
    return result


def display(result):
    print(f"{result['task']}  外延数 {result['extension_count']}  "
          f"重算分量 {result['recomputed_components']}，复用 {result['reused_components']}")
    if "answer" in result:
        answer = {True: "是", False: "否", None: "无外延，无实质判定"}[result["answer"]]
        print(f"  {display_name(result['argument'])}  {answer}  "
              f"正见证数 {result['positive_count']}，反见证数 {result['negative_count']}")
    w = result.get("witness")
    if w is not None:
        print("  见证", display_set(w["extension"] if isinstance(w, dict) else w))


def main():
    parser = argparse.ArgumentParser(description="按分量求单项任务。可处理至多 512 个顶点，每个弱连通分量至多 16 点。")
    parser.add_argument("graph", help="JSON 输入；- 表示标准输入")
    parser.add_argument("task", choices=[f"{m}-{s}" for m in MODES for s in SEM])
    parser.add_argument("--query", help="DC、DS 的论点名")
    edit = parser.add_mutually_exclusive_group()
    edit.add_argument("--add", nargs=2, metavar=("源", "目标"))
    edit.add_argument("--remove", nargs=2, metavar=("源", "目标"))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    cache = {}
    try:
        graph = Graph.load(args.graph, limit=TOTAL_LIMIT)
        edge = args.add or args.remove
        modified = graph.edit(tuple(edge), args.add is not None) if edge else None
        before = run_task(graph, args.task, args.query, cache)
        if modified is None:
            result = before
        else:
            after = run_task(modified, args.task, args.query, cache)
            result = {"edit": {"operation": "add" if args.add else "remove", "edge": edge},
                      "before": before, "after": after}
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(2, f"输入错误：{error}\n")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif modified is None:
        display(before)
    else:
        print("【改动前】")
        display(before)
        print("【改动后】")
        display(after)


if __name__ == "__main__":
    main()
