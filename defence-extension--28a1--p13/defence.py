"""有限 Dung 图的三种外延。仅依赖 Python 标准库。"""
import argparse
import json
import sys
from pathlib import Path

SEMANTICS = ("grounded", "preferred", "stable")
MAX_ARGUMENTS = 16


class Graph:
    def __init__(self, arguments, attacks, *, limit=MAX_ARGUMENTS):
        if not isinstance(arguments, list) or not all(
            isinstance(n, str) and n.strip() and n.isprintable() for n in arguments
        ):
            raise ValueError("arguments 须为非空白、可打印的字符串数组（允许空数组）")
        if len(arguments) > limit:
            raise ValueError(f"当前模式最多处理 {limit} 个论点")
        if len(set(arguments)) != len(arguments):
            raise ValueError("论点重复")
        if not isinstance(attacks, list):
            raise ValueError("attacks 须为二元边数组")
        self.nodes = sorted(arguments)
        self.index = {node: i for i, node in enumerate(self.nodes)}
        self.edges = set()
        self.incoming = [0] * len(arguments)
        self.outgoing = [0] * len(arguments)
        for edge in attacks:
            if not isinstance(edge, (tuple, list)) or len(edge) != 2 or not all(
                isinstance(n, str) and n in self.index for n in edge
            ):
                raise ValueError(f"边须连接两个已声明的论点，收到 {edge!r}")
            a, b = edge
            if (a, b) in self.edges:
                raise ValueError(f"边重复 {edge!r}")
            self.edges.add((a, b))
            self.incoming[self.index[b]] |= 1 << self.index[a]
            self.outgoing[self.index[a]] |= 1 << self.index[b]

    @classmethod
    def load(cls, path, *, limit=MAX_ARGUMENTS):
        raw = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict) or set(data) != {"arguments", "attacks"}:
            raise ValueError("图对象需要且仅接受 arguments 与 attacks 两个字段")
        return cls(data["arguments"], data["attacks"], limit=limit)

    def edit(self, edge, adding):
        a, b = edge
        if a not in self.index or b not in self.index:
            raise ValueError("改边端点必须已在图中声明")
        if adding == (edge in self.edges):
            raise ValueError("待添加的边已存在" if adding else "待撤除的边不存在")
        return Graph(self.nodes, list(self.edges ^ {edge}), limit=len(self.nodes))

    def names(self, mask):
        return [n for i, n in enumerate(self.nodes) if mask & (1 << i)]

    def as_json(self):
        return {"arguments": self.nodes, "attacks": sorted(self.edges)}


def solve(graph):
    universe = (1 << len(graph.nodes)) - 1
    attacked = [0] * (universe + 1)
    admissible = [0]
    stable = [0] if universe == 0 else []
    for candidate in range(1, universe + 1):
        low = candidate & -candidate
        attacks = attacked[candidate ^ low] | graph.outgoing[low.bit_length() - 1]
        attacked[candidate] = attacks
        if candidate & attacks:
            continue
        if attacks | candidate == universe:
            stable.append(candidate)
        if all(not (incoming & ~attacks) for i, incoming in enumerate(graph.incoming)
               if candidate & (1 << i)):
            admissible.append(candidate)

    # Every proper superset is larger. Keep *all* inclusion-maximal sets.
    preferred = []
    for candidate in sorted(admissible, key=int.bit_count, reverse=True):
        if not any(candidate & other == candidate for other in preferred):
            preferred.append(candidate)

    current = 0
    rounds = []
    while True:
        following = sum(1 << i for i, incoming in enumerate(graph.incoming)
                        if not incoming & ~attacked[current])
        rounds.append({"from": graph.names(current), "to": graph.names(following),
                       "added": graph.names(following & ~current), "fixed": current == following})
        if following == current:
            break
        current = following
    families = {"grounded": [current], "preferred": preferred, "stable": stable}
    return {k: sorted(graph.names(mask) for mask in masks) for k, masks in families.items()}, rounds


def witness(graph, group, query):
    accepted = set(group)
    obligations = []
    for source, target in sorted(graph.edges):
        if target == query:
            defenders = [[n, source] for n in group if (n, source) in graph.edges]
            obligations.append({"attack": [source, target], "counterattacks": defenders})
    attacks_from_group = [r["attack"] for r in obligations if r["attack"][0] in accepted]
    label = "in" if query in accepted else ("out" if attacks_from_group else "undec")
    return {"extension": group, "label": label, "attacks_from_extension": attacks_from_group,
            "defence_obligations": obligations}


def query_result(graph, family, query):
    positive, negative = [], []
    for group in family:
        record = witness(graph, group, query)
        (positive if query in group else negative).append(record)
    if not family:
        state = "no_extensions"
    elif positive and negative:
        state = "some"
    else:
        state = "all" if positive else "none"
    return {"argument": query, "status": state, "credulous": bool(positive),
            "skeptical": (not negative) if family else None,
            "forall_logical": not negative, "positive_count": len(positive),
            "negative_count": len(negative), "positive": positive, "negative": negative}


def report(graph, query):
    if query is not None and query not in graph.index:
        raise ValueError(f"查无论点 {query!r}")
    families, rounds = solve(graph)
    result = {}
    for name, families_here in families.items():
        result[name] = {"extension_count": len(families_here), "extensions": families_here}
        if query is not None:
            result[name]["query"] = query_result(graph, families_here, query)
    return {"graph": graph.as_json(), "grounded_rounds": rounds, "semantics": result}


def compare(before, after):
    deltas = {}
    for name in SEMANTICS:
        left, right = (section["semantics"][name] for section in (before, after))
        first, second = (set(map(tuple, item["extensions"])) for item in (left, right))
        delta = {"removed": sorted(first - second), "added": sorted(second - first)}
        if "query" in left:
            delta["query_change"] = {key: [left["query"][key], right["query"][key]]
                                     for key in ("status", "credulous", "skeptical")}
        deltas[name] = delta
    return deltas


def display_name(name):
    return name if name.isalnum() else json.dumps(name, ensure_ascii=False)


def display_edge(pair):
    return " → ".join(map(display_name, pair))


def display_set(group):
    return "{" + ", ".join(map(display_name, group)) + "}" if group else "∅"


def display_family(groups):
    return " / ".join(display_set(group) for group in groups) or "无外延"


STATUS = {"all": "全部", "some": "部分", "none": "零个", "no_extensions": "无外延"}
LABEL = {"in": "纳入", "out": "被外延成员反驳", "undec": "未决"}


def display_report(section):
    graph = section["graph"]
    print("论点", display_set(graph["arguments"]))
    print("反驳边", "，".join(map(display_edge, graph["attacks"])) or "无")
    for i, step in enumerate(section["grounded_rounds"], 1):
        message = "已达不动点" if step["fixed"] else "新增 " + display_set(step["added"])
        print(f"  F 第 {i} 轮  {display_set(step['from'])} → {display_set(step['to'])}   {message}")
    for name, data in section["semantics"].items():
        print(f"{name}  共 {data['extension_count']} 个外延   {display_family(data['extensions'])}")
        if "query" not in data:
            continue
        q = data["query"]
        print(f"  {display_name(q['argument'])}：{STATUS[q['status']]}；正见证 {q['positive_count']}，反见证 {q['negative_count']}")
        if q["status"] == "no_extensions":
            print("  可信接受为假，怀疑式接受无实质判定；纯全称量化为真。")
        for record in q["positive"] + q["negative"]:
            print(f"    {display_set(record['extension'])}  {LABEL[record['label']]}")
            for obligation in record["defence_obligations"]:
                counters = "、".join(map(display_edge, obligation["counterattacks"]))
                print(f"      {display_edge(obligation['attack'])}；外延反击：{counters or '无'}")
            if not record["defence_obligations"]:
                print("      无入边，防御条件自动满足。")


def main():
    parser = argparse.ArgumentParser(description="比较有限 Dung 图的 grounded、preferred、stable 外延与归属见证。")
    parser.add_argument("graph", help="UTF-8 JSON 图文件；用 - 从标准输入读取")
    parser.add_argument("--query", metavar="论点", help="查询全部、部分、零个或无外延，并列出见证")
    edit = parser.add_mutually_exclusive_group()
    edit.add_argument("--add", nargs=2, metavar=("源", "目标"), help="增加一条反驳，比较前后")
    edit.add_argument("--remove", nargs=2, metavar=("源", "目标"), help="撤销一条反驳，比较前后")
    parser.add_argument("--json", action="store_true", help="将完整证据以 JSON 写到标准输出")
    args = parser.parse_args()
    try:
        graph = Graph.load(args.graph)
        edge = args.add or args.remove
        modified = graph.edit(tuple(edge), args.add is not None) if edge else None
        before = report(graph, args.query)
        if modified is None:
            result = before
        else:
            after = report(modified, args.query)
            result = {"edit": {"operation": "add" if args.add else "remove", "edge": edge},
                      "before": before, "after": after, "delta": compare(before, after)}
    except (ValueError, OSError, RecursionError) as error:
        parser.exit(2, f"输入错误：{error}\n")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif modified is None:
        display_report(result)
    else:
        print("【改动前】")
        display_report(before)
        print("\n【改动后】", "添加" if args.add else "撤销", display_edge(edge))
        display_report(after)
        print("\n【外延变化】")
        for name, delta in result["delta"].items():
            print(f"{name}  移除 {display_family(delta['removed']) if delta['removed'] else '无'}"
                  f"  新增 {display_family(delta['added']) if delta['added'] else '无'}")


if __name__ == "__main__":
    main()
