"""Earley recognition with a binarized shared packed forest over token positions."""
import argparse
import json
import math
import sys
from collections import defaultdict, deque
from pathlib import Path


class InputError(ValueError):
    pass


class ResourceLimit(InputError):
    pass


def name(value):
    return isinstance(value, str) and bool(value)


def grammar(document):
    if not isinstance(document, dict) or not name(document.get("start")):
        raise InputError("start must be a nonempty string")
    rules = document.get("rules")
    if not isinstance(rules, list) or not 1 <= len(rules) <= 96:
        raise InputError("rules must be a list of 1 to 96 productions")
    normalized = []
    for i, production in enumerate(rules):
        if not isinstance(production, list) or len(production) != 2:
            raise InputError(f"rule {i}: expected [lhs, rhs]")
        lhs, rhs = production
        if not name(lhs) or not isinstance(rhs, list):
            raise InputError(f"rule {i}: expected a named lhs and an rhs array")
        if not rhs:
            raise InputError(f"rule {i}: epsilon productions are unsupported")
        if len(rhs) > 64:
            raise InputError(f"rule {i}: maximum rhs length is 64")
        symbols = []
        for atom in rhs:
            if name(atom):
                symbols.append(("t", atom))
            elif isinstance(atom, dict) and set(atom) == {"ref"} and name(atom["ref"]):
                symbols.append(("n", atom["ref"]))
            else:
                raise InputError(f"rule {i}: expected a token string or {{\"ref\": name}}")
        normalized.append((lhs, tuple(symbols)))
    if len(set(normalized)) != len(normalized):
        raise InputError("duplicate productions")
    by_lhs = defaultdict(list)
    for i, (lhs, _) in enumerate(normalized):
        by_lhs[lhs].append(i)
    if document["start"] not in by_lhs:
        raise InputError("undefined start symbol")
    units = {s: set() for s in by_lhs}
    for lhs, rhs in normalized:
        for kind, symbol in rhs:
            if kind == "n" and symbol not in by_lhs:
                raise InputError(f"undefined symbol {symbol!r}")
        if len(rhs) == 1 and rhs[0][0] == "n":
            units[lhs].add(rhs[0][1])
    # A cycle consisting entirely of unit steps could repeat on one token span.
    while units:
        ready = {s for s, children in units.items() if not children}
        if not ready:
            raise InputError("cyclic unit productions are unsupported")
        units = {s: children - ready for s, children in units.items() if s not in ready}
    return document["start"], normalized, by_lhs


class Forest:
    def __init__(self):
        self.families = defaultdict(dict)
        self.edge_count = 0

    def add(self, node, *children):
        if children not in self.families[node]:
            if self.edge_count >= 250_000:
                raise ResourceLimit("packed family limit (250000) reached")
            self.families[node][children] = None
            self.edge_count += 1

    def counts(self, root):
        """Iterative postorder; only nodes reachable from the accepted root count."""
        counts = {}
        stack = [(root, False)]
        while stack:
            node, leaving = stack.pop()
            if node in counts:
                continue
            if leaving:
                counts[node] = sum(math.prod(counts[c] for c in children)
                                   for children in self.families[node])
            else:
                stack.append((node, True))
                for children in self.families[node]:
                    stack.extend((c, False) for c in children if c not in counts)
        return counts

    def witness(self, root, rank, counts):
        """Unrank one derivation. Emit flat tree rows and omit prefix scaffolding."""
        tree = []
        stack = [(root, rank, None)]
        while stack:
            node, index, parent = stack.pop()
            if node[0] == "t":
                tree.append({"token": node[1], "span": [node[2], node[2] + 1]})
                tree[parent]["children"].append(len(tree) - 1)
                continue
            for children in self.families[node]:
                size = math.prod(counts[c] for c in children)
                if index < size:
                    break
                index -= size
            if node[0] == "n":
                row = {"symbol": node[1], "span": list(node[2:]),
                       "rule": children[0][1], "children": []}
                if parent is not None:
                    tree[parent]["children"].append(len(tree))
                parent = len(tree)
                tree.append(row)
            for child in reversed(children):
                index, child_rank = divmod(index, counts[child])
                stack.append((child, child_rank, parent))
        return tree

    def export(self, root, counts):
        ids = {node: i for i, node in enumerate(counts)}
        nodes = []
        for node in ids:
            row = {"key": list(node), "families": [[ids[c] for c in family]
                                                   for family in self.families[node]]}
            nodes.append(row)
        return {"root": ids[root], "nodes": nodes}


def divergence(trees, counts, rules, tokens):
    """First rule or partition disagreement along aligned preorder paths."""
    if len(trees) < 2:
        return None
    left, right = trees
    stack = [(0, 0, ())]
    while stack:
        i, j, path = stack.pop()
        a, b = left[i], right[j]
        if "token" in a:
            continue
        left_spans = [left[k]["span"] for k in a["children"]]
        right_spans = [right[k]["span"] for k in b["children"]]
        if a["rule"] != b["rule"] or left_spans != right_spans:
            alternatives = []
            for row, spans in ((a, left_spans), (b, right_spans)):
                lhs, rhs = rules[row["rule"]]
                source = [value if kind == "t" else {"ref": value} for kind, value in rhs]
                alternatives.append({"rule": row["rule"], "source": [lhs, source],
                                     "child_spans": spans})
            start, end = a["span"]
            key = ("n", a["symbol"], start, end)
            return {"reason": "rule_choice" if a["rule"] != b["rule"] else "span_split",
                    "symbol": a["symbol"], "span": [start, end], "tokens": tokens[start:end],
                    "tree_path": list(path), "witness_rows": [i, j],
                    "local_parse_count": counts[key], "alternatives": alternatives}
        for k in reversed(range(len(a["children"]))):
            stack.append((a["children"][k], b["children"][k], path + (k,)))
    raise AssertionError("distinct derivation ranks yielded identical trees")


def parse(document, tokens, include_forest=False, diagnose=False):
    return parse_compiled(grammar(document), tokens, include_forest, diagnose)


def parse_compiled(compiled, tokens, include_forest=False, diagnose=False, continuations=False):
    start, rules, by_lhs = compiled
    if not isinstance(tokens, list) or any(not name(t) for t in tokens):
        raise InputError("tokens must be an array of nonempty strings")
    if len(tokens) > 128:
        raise InputError("maximum token count is 128")
    n = len(tokens)
    chart = [set() for _ in range(n + 1)]
    agendas = [deque() for _ in chart]
    waiting = [defaultdict(list) for _ in chart]
    forest = Forest()
    items = 0

    def enqueue(end, state):
        nonlocal items
        if state not in chart[end]:
            if items >= 100_000:
                raise ResourceLimit("chart item limit (100000) reached")
            chart[end].add(state)
            agendas[end].append(state)
            items += 1

    def advance(state, mid, end, child):
        rule, dot, origin = state
        node = ("p", rule, dot + 1, origin, end)
        if dot:
            forest.add(node, ("p", rule, dot, origin, mid), child)
        else:
            forest.add(node, child)
        enqueue(end, (rule, dot + 1, origin))

    for r in by_lhs[start]:
        enqueue(0, (r, 0, 0))
    for end, agenda in enumerate(agendas):
        while agenda:
            state = agenda.popleft()
            r, dot, origin = state
            lhs, rhs = rules[r]
            if dot == len(rhs):
                node = ("n", lhs, origin, end)
                first_completion = node not in forest.families
                forest.add(node, ("p", r, dot, origin, end))
                if first_completion:
                    for prev in waiting[origin][lhs]:
                        advance(prev, origin, end, node)
                continue
            kind, symbol = rhs[dot]
            if kind == "n":
                waiting[end][symbol].append(state)
                for predicted in by_lhs[symbol]:
                    enqueue(end, (predicted, 0, end))
            elif end < n and symbol == tokens[end]:
                leaf = ("t", symbol, end)
                forest.add(leaf)
                advance(state, end, end + 1, leaf)

    root = ("n", start, 0, n)
    accepted = root in forest.families
    counts = forest.counts(root) if accepted else {}
    total = counts.get(root, 0)
    result = {"accepted": accepted, "ambiguous": total > 1, "parse_count": total,
              "chart_sizes": list(map(len, chart)), "forest_nodes": len(counts),
              "packed_families": sum(len(forest.families[node]) for node in counts),
              "witnesses": [forest.witness(root, i, counts) for i in range(min(2, total))]}
    if include_forest:
        result["forest"] = forest.export(root, counts) if accepted else {"root": None, "nodes": []}
    def next_tokens(pos):
        expected = set()
        for r, dot, _ in chart[pos]:
            rhs = rules[r][1]
            if dot < len(rhs) and rhs[dot][0] == "t":
                expected.add(rhs[dot][1])
        return sorted(expected)

    if continuations:
        result["next_tokens"] = next_tokens(n)
    if diagnose:
        result["divergence"] = divergence(result["witnesses"], counts, rules, tokens)
    if not accepted:
        pos = max(i for i, column in enumerate(chart) if column)
        result["failure"] = {"position": pos, "expected_tokens": next_tokens(pos),
                             "could_end_here": ("n", start, 0, pos) in forest.families}
    return result


def outline(tree):
    pieces = []
    stack = [0]
    while stack:
        i = stack.pop()
        if i is None:
            pieces.append(")")
        else:
            row = tree[i]
            if "symbol" in row:
                pieces.append((" " if pieces else "") + f'({row["symbol"]}#{row["rule"]}')
                stack.append(None)
                stack.extend(reversed(row["children"]))
            else:
                pieces.append(" " + json.dumps(row["token"], ensure_ascii=False))
    return "".join(pieces)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("grammar_file", help="UTF-8 JSON grammar")
    parser.add_argument("tokens", nargs="*", help="one argument per token")
    parser.add_argument("--json", action="store_true", help="emit structured output")
    parser.add_argument("--forest", action="store_true", help="include the root-reachable packed forest in JSON")
    parser.add_argument("--diagnose", action="store_true", help="show the first local witness disagreement")
    args = parser.parse_intermixed_args(argv)
    try:
        data = json.loads(Path(args.grammar_file).read_text(encoding="utf-8"))
        result = parse(data, args.tokens, args.forest, args.diagnose)
    except (InputError, OSError, UnicodeError, json.JSONDecodeError, RecursionError) as e:
        print(f"input error: {e}", file=sys.stderr)
        return 2
    if args.json or args.forest:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        status = "AMBIGUOUS" if result["ambiguous"] else "ACCEPTED" if result["accepted"] else "REJECTED"
        print(f'{status}  parses={result["parse_count"]}  chart={result["chart_sizes"]}')
        for i, tree in enumerate(result["witnesses"], 1):
            print(f"{i}. {outline(tree)}")
        if result.get("divergence"):
            print(json.dumps(result["divergence"], ensure_ascii=False))
        if "failure" in result:
            print(json.dumps(result["failure"], ensure_ascii=False))
    return 0 if result["accepted"] else 1


if __name__ == "__main__":
    sys.exit(main())
