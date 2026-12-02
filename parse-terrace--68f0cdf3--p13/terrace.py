"""Exact CNF chart parsing and 1-based random access to witnesses."""
from collections import defaultdict
from dataclasses import dataclass, field
from itertools import chain, product
from operator import attrgetter
import json


def symbol(value):
    return isinstance(value, str) and value.isidentifier()


def token(value):
    return isinstance(value, str) and len(value) > 0


@dataclass(frozen=True)
class Rule:
    number: int
    lhs: str
    kind: str
    rhs: tuple


class Grammar:
    def __init__(self, document):
        if not isinstance(document, dict) or set(document) != {"start", "rules"}:
            raise ValueError("文法对象需要 start 和 rules 两个字段")
        self.start = document["start"]
        rules = document["rules"]
        if not symbol(self.start) or not isinstance(rules, list) or not rules:
            raise ValueError("开始符须为标识符，rules 须为非空数组")
        self.lexicon = defaultdict(list)
        self.by_pair = defaultdict(list)
        self.epsilon = None
        self.duplicates = []
        seen, declared = set(), set()
        for number, raw in enumerate(rules, 1):
            if not isinstance(raw, dict) or not symbol(raw.get("lhs")):
                raise ValueError(f"规则 #{number} 的 lhs 须为标识符")
            lhs = raw["lhs"]
            if set(raw) == {"lhs", "token"} and token(raw["token"]):
                kind, rhs = "token", (raw["token"],)
            elif (set(raw) == {"lhs", "pair"} and isinstance(raw["pair"], list)
                  and len(raw["pair"]) == 2 and all(symbol(x) for x in raw["pair"])):
                kind, rhs = "pair", tuple(raw["pair"])
            elif set(raw) == {"lhs", "epsilon"} and raw["epsilon"] is True and lhs == self.start:
                kind, rhs = "epsilon", ()
            else:
                raise ValueError(f"规则 #{number} 需要非空 token、两个非终结符 pair 或开始符 epsilon:true")
            declared.add(lhs)
            identity = lhs, kind, rhs
            if identity in seen:
                self.duplicates.append(number)
                continue
            seen.add(identity)
            rule = Rule(number, lhs, kind, rhs)
            if kind == "token":
                self.lexicon[rhs[0]].append(rule)
            elif kind == "pair":
                self.by_pair[rhs].append(rule)
            else:
                self.epsilon = rule
        if self.start not in declared:
            raise ValueError("开始符缺少产生式")
        for rule in chain.from_iterable(self.by_pair.values()):
            for name in rule.rhs:
                if name not in declared:
                    raise ValueError(f"规则 #{rule.number} 引用了未定义的非终结符 {name}")
                if self.epsilon and name == self.start:
                    raise ValueError(f"规则 #{rule.number} 引用了可空开始符 {name}")

    def matching_rules(self, left, right):
        """Return rule-number-ordered matches and the number of pair candidates tried."""
        pair_count = len(left) * len(right)
        if pair_count == 1:
            pair = next(iter(left)), next(iter(right))
            return self.by_pair.get(pair, ()), 1
        if pair_count <= len(self.by_pair):
            buckets = [self.by_pair[pair] for pair in product(left, right) if pair in self.by_pair]
            probes = pair_count
        else:
            buckets = [rules for (a,b), rules in self.by_pair.items() if a in left and b in right]
            probes = len(self.by_pair)
        if len(buckets) == 1:
            return buckets[0], probes
        return sorted(chain.from_iterable(buckets), key=attrgetter("number")), probes

    def parse(self, tokens):
        if not isinstance(tokens, list) or not all(token(t) for t in tokens):
            raise ValueError("输入须为 JSON 数组，每个 token 是非空字符串")
        return Forest(self, tokens)


@dataclass
class Family:
    rule: Rule
    left: "Node | None"
    right: "Node | None"
    size: int


@dataclass
class Node:
    name: str
    begin: int
    end: int
    count: int = 0
    families: list = field(default_factory=list)


class Forest:
    def __init__(self, grammar, tokens):
        self.tokens = tuple(tokens)
        self.cells = {}
        self.node_count = 0
        self.family_count = 0
        self.pair_probes = 0
        n = len(tokens)
        if n == 0 and grammar.epsilon:
            self._add(0, 0, grammar.epsilon)
        for i, word in enumerate(tokens):
            for rule in grammar.lexicon.get(word, ()):
                self._add(i, i + 1, rule)
        for length in range(2, n + 1):
            for begin in range(n + 1 - length):
                end = begin + length
                for cut in range(begin + 1, end):
                    left, right = self.cells.get((begin, cut)), self.cells.get((cut, end))
                    if left and right:
                        rules, probes = grammar.matching_rules(left, right)
                        self.pair_probes += probes
                        for rule in rules:
                            a, b = rule.rhs
                            self._add(begin, end, rule, left[a], right[b])
        self.root = self.cells.get((0, n), {}).get(grammar.start)
        self.count = self.root.count if self.root else 0

    def _add(self, begin, end, rule, left=None, right=None):
        cell = self.cells.setdefault((begin, end), {})
        node = cell.get(rule.lhs)
        if node is None:
            node = cell[rule.lhs] = Node(rule.lhs, begin, end)
            self.node_count += 1
        size = left.count * right.count if left else 1
        node.families.append(Family(rule, left, right, size))
        node.count += size
        self.family_count += 1

    def chart(self):
        spans = sorted(self.cells, key=lambda span: (span[1] - span[0], span[0]))
        return [{"span": [i, j], "symbols": {name: str(node.count) for name, node in
                sorted(self.cells[i, j].items())}} for i, j in spans]

    def witness(self, rank):
        if type(rank) is not int or not 1 <= rank <= self.count:
            raise ValueError(f"树序号须介于 1 与 {self.count} 之间" if self.count else "本句无见证树")
        # The work stack visits one tree in leftmost derivation order.
        pending = [(self.root, rank - 1)]
        steps, brackets = [], []
        while pending:
            item = pending.pop()
            if isinstance(item, str):
                brackets.append(item)
                continue
            node, offset = item
            for family in node.families:
                if offset < family.size:
                    break
                offset -= family.size
            rule = family.rule
            step = {"span": [node.begin, node.end], "rule": rule.number, "lhs": rule.lhs,
                    "kind": rule.kind, "rhs": list(rule.rhs)}
            brackets.append("(" + node.name + " ")
            if family.left is not None:
                left_rank, right_rank = divmod(offset, family.right.count)
                step["split"] = family.left.end
                pending.extend([")", (family.right, right_rank), " ", (family.left, left_rank)])
            else:
                literal = json.dumps(rule.rhs[0], ensure_ascii=False) if rule.rhs else "ε"
                brackets.extend([literal, ")"])
            steps.append(step)
        return {"rank": str(rank), "tree": "".join(brackets), "steps": steps}


    def compare(self, first, second):
        # In this grammar every step in one tree has a distinct token span.
        left, right = (self.witness(rank) for rank in (first, second))
        by_span = [{tuple(step["span"]): step for step in w["steps"]} for w in (left, right)]
        differences, choices = [], []
        spans = sorted(by_span[0].keys() | by_span[1].keys(), key=lambda s: (s[0], -s[1]))
        for span in spans:
            a, b = (index.get(span) for index in by_span)
            if a == b:
                continue
            differences.append({"span": list(span), "first": a, "second": b})
            if a and b and a["lhs"] == b["lhs"]:
                choices.append(span)
        # Common tree spans are nested or disjoint. In preorder a changed parent
        # contains a smaller changed choice iff its next listed choice starts inside.
        minimal = [list(span) for i, span in enumerate(choices)
                   if i + 1 == len(choices) or choices[i + 1][0] >= span[1]]
        return {"ranks": [str(first), str(second)], "minimal_choices": minimal,
                "differences": differences}


def unique_object(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"JSON 对象字段重复 {key!r}")
        data[key] = value
    return data


def rule_text(step):
    rhs = " ".join(step["rhs"])
    if step["kind"] == "token":
        rhs = json.dumps(rhs, ensure_ascii=False)
    cut = f'　切分 {step["split"]}' if "split" in step else ""
    return f'{step["lhs"]} → {rhs or "ε"}{cut}'


def human_report(data):
    words = json.dumps(data["tokens"], ensure_ascii=False)
    lines = [f'输入 {words}', f'开始符 {data["start"]}　派生树 {data["count"]} 棵',
             f'图表含 {data["nodes"]} 个符号节点、{data["families"]} 个打包选择']
    if data["duplicate_rules"]:
        lines.append(f'重复规则已合并 {data["duplicate_rules"]}')
    if "chart" in data:
        lines.append("图表　[起,止)　非终结符 × 派生数")
        for cell in data["chart"]:
            i, j = cell["span"]
            labels = "　".join(f"{name}×{count}" for name, count in cell["symbols"].items())
            lines.append(f"  [{i},{j})　{labels}")
    for item in data["witnesses"]:
        lines.extend(["", f'树 #{item["rank"]}　{item["tree"]}', "最左推导　按下列顺序展开"])
        for step in item["steps"]:
            i, j = step["span"]
            lines.append(f'  #{step["rule"]:<3} [{i},{j})　{rule_text(step)}')
    if "comparison" in data:
        diff = data["comparison"]
        a, b = diff["ranks"]
        lines.append(f"\n见证差异　树 #{a} 与 #{b}")
        if not diff["differences"]:
            lines.append("两棵树的全部规则与切分一致")
        for i, j in diff["minimal_choices"]:
            excerpt = json.dumps(data["tokens"][i:j], ensure_ascii=False)
            lines.append(f"最小共同选择区间 [{i},{j})　{excerpt}")
        for row in diff["differences"]:
            i, j = row["span"]
            lines.append(f"  [{i},{j})")
            for side, rank in zip(("first", "second"), (a, b)):
                step = row[side]
                detail = f'规则 #{step["rule"]}　{rule_text(step)}' if step else "无此区间"
                lines.append(f"    树 #{rank}　{detail}")
    return "\n".join(lines)


def main():
    import argparse
    from pathlib import Path
    import sys

    cli = argparse.ArgumentParser(description="句法层台 · CNF 图表、精确树数与最左推导")
    cli.add_argument("grammar", help="UTF-8 JSON 文法文件路径")
    cli.add_argument("tokens", help="JSON token 数组，或 - 从标准输入读取")
    cli.add_argument("--tree", metavar="K", type=int, action="append", default=[],
                     help="提取从 1 开始的第 K 棵树，可重复")
    cli.add_argument("--compare", metavar=("A", "B"), type=int, nargs=2,
                     help="按词元区间对比两棵指定序号的树，标出最小共同选择区间")
    cli.add_argument("--chart", action="store_true", help="列出所有非空图表格")
    cli.add_argument("--json", action="store_true", help="输出 JSON，计数和树序号为十进制字符串")
    args = cli.parse_args()
    try:
        grammar = Grammar(json.loads(Path(args.grammar).read_text(encoding="utf-8"),
                                     object_pairs_hook=unique_object))
        raw = sys.stdin.read() if args.tokens == "-" else args.tokens
        tokens = json.loads(raw, object_pairs_hook=unique_object)
        forest = grammar.parse(tokens)
        report = {"start": grammar.start, "tokens": tokens, "count": str(forest.count),
                  "accepted": bool(forest.count), "nodes": forest.node_count,
                  "families": forest.family_count, "duplicate_rules": grammar.duplicates,
                  "witnesses": [forest.witness(rank) for rank in args.tree]}
        if args.compare:
            report["comparison"] = forest.compare(*args.compare)
        if args.chart:
            report["chart"] = forest.chart()
        print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else human_report(report))
    except (OSError, ValueError, RecursionError) as exc:
        cli.exit(2, f"输入错误 · {exc}\n")


if __name__ == "__main__":
    main()
