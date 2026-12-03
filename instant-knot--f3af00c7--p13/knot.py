"""Instant Knot • named, instantaneous Boolean equations, single-tick semantics."""
from collections import deque
from dataclasses import dataclass
from itertools import product
from pathlib import Path
import argparse
import json
import re
import sys

MAX_WIRES = 128
MAX_TOKENS = 100
MODEL_CAP = 14
CONDITION_CAP = 6
NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
TOK = re.compile(r"\s+|[A-Za-z_][A-Za-z0-9_]*|[01()]")
OPS = {"and", "or", "not", "input"}
LABEL = {
    "constructive": "可构造",
    "unique_suspended": "唯一自洽，但不能逐门构造",
    "multiple": "多个自洽解",
    "inconsistent": "无自洽解",
    "unclassified": "悬置，经典枚举超出上限",
}


class CircuitError(ValueError):
    pass


@dataclass(frozen=True)
class Expr:
    op: str
    args: tuple = ()
    name: str = ""

    def show(self):
        if self.op in ("wire", "const"):
            return self.name
        if self.op == "not":
            return f"(NOT {self.args[0].show()})"
        return f"({self.args[0].show()} {self.op.upper()} {self.args[1].show()})"


class Parser:
    def __init__(self, source):
        self.tokens = []
        cursor = 0
        for match in TOK.finditer(source):
            if cursor != match.start():
                raise CircuitError(f"非法字符 {source[cursor:match.start()]!r}")
            cursor = match.end()
            if not match[0].isspace():
                self.tokens.append(match[0])
        if cursor != len(source):
            raise CircuitError(f"非法字符 {source[cursor:]!r}")
        if len(self.tokens) > MAX_TOKENS:
            raise CircuitError(f"每个表达式最多 {MAX_TOKENS} 个词元")
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else ""

    def parse(self, level=1):
        token = self.peek()
        self.pos += 1
        if token.lower() == "not":
            left = Expr("not", (self.parse(3),))
        elif token == "(":
            left = self.parse()
            if self.peek() != ")":
                raise CircuitError("缺少右括号")
            self.pos += 1
        elif token in ("0", "1"):
            left = Expr("const", name=token)
        elif NAME.fullmatch(token) and token.lower() not in OPS:
            left = Expr("wire", name=token)
        else:
            raise CircuitError(f"此处需要信号、常量或括号，读到 {token or '行尾'}")
        while True:
            op = self.peek().lower()
            precedence = {"or": 1, "and": 2}.get(op, 0)
            if precedence < level:
                break
            self.pos += 1
            left = Expr(op, (left, self.parse(precedence + 1)))
        return left


def leaves(expr):
    if expr.op == "wire":
        yield expr.name
    for child in expr.args:
        yield from leaves(child)


@dataclass
class Circuit:
    inputs: list
    equations: dict


def read_circuit(source):
    inputs, equations, definitions = [], {}, {}
    for line_no, raw in enumerate(source.splitlines(), 1):
        line = raw.partition("#")[0].strip()
        if not line:
            continue
        try:
            inp = re.fullmatch(r"input\s+([A-Za-z_][A-Za-z0-9_]*)", line, re.I)
            if inp:
                name = inp[1]
            else:
                name, sep, rhs = line.partition("=")
                name = name.strip()
                if not sep or not NAME.fullmatch(name):
                    raise CircuitError("需要 input 名 或 信号 = 表达式")
            if name in definitions or name.lower() in OPS:
                raise CircuitError(f"名称重复或已保留 {name}")
            if len(definitions) >= MAX_WIRES:
                raise CircuitError(f"最多 {MAX_WIRES} 根具名线（含输入）")
            definitions[name] = line_no
            if inp:
                inputs.append(name)
            else:
                parser = Parser(rhs)
                equations[name] = parser.parse()
                if parser.peek():
                    raise CircuitError(f"意外词元 {parser.peek()!r}")
        except CircuitError as exc:
            raise CircuitError(f"第 {line_no} 行：{exc}") from exc
    if not equations:
        raise CircuitError("至少需要一条方程")
    for name, expr in equations.items():
        for wire in leaves(expr):
            if wire not in definitions:
                raise CircuitError(f"第 {definitions[name]} 行：未定义信号 {wire}")
    return Circuit(inputs, equations)


def value(expr, state):
    """Return a ternary result, a sufficient local gate proof, and live blockers."""
    if expr.op in ("const", "wire"):
        bit = int(expr.name) if expr.op == "const" else state[expr.name]
        if bit is None:
            return None, "", {expr.name}
        return bit, f"{expr.name}={bit}" if expr.op == "wire" else f"常量 {bit}", set()
    left, why, need = value(expr.args[0], state)
    if expr.op == "not":
        if left is None:
            return None, "", need
        return 1-left, f"NOT({why})", set()
    control = 0 if expr.op == "and" else 1
    gate = expr.op.upper()
    if left == control:
        return control, f"{gate} 左端控制值 {control}（{why}）", set()
    right, why_r, need_r = value(expr.args[1], state)
    if right == control:
        return control, f"{gate} 右端控制值 {control}（{why_r}）", set()
    if left is None or right is None:
        return None, "", need | need_r
    return 1-control, f"{gate} 双端（{why}，{why_r}）", set()


def propagate(circuit, inputs):
    state = {**inputs, **dict.fromkeys(circuit.equations)}
    rounds = []
    while True:
        events = []
        for name, expr in circuit.equations.items():
            if state[name] is None:
                bit, why, _ = value(expr, state)
                if bit is not None:
                    events.append({"wire": name, "bit": bit, "gate": expr.show(), "reason": why})
        if not events:
            return state, rounds
        for event in events:
            state[event["wire"]] = event["bit"]
        rounds.append(events)


def classical(expr, assignment):
    if expr.op == "wire":
        return assignment[expr.name]
    if expr.op == "const":
        return int(expr.name)
    a = classical(expr.args[0], assignment)
    if expr.op == "not":
        return 1 - a
    if expr.op == "and":
        return a and classical(expr.args[1], assignment)
    return a or classical(expr.args[1], assignment)


def enumerate_models(circuit, state, cap):
    """Extend the proved bits, then check every equation with ordinary Boolean gates."""
    residual = [wire for wire in circuit.equations if state[wire] is None]
    report = {"exact": False, "count": None, "witnesses": [], "tested": 0,
              "cap": cap, "residual": residual}
    if len(residual) > cap:
        return report
    count = 0
    for bits in product((0, 1), repeat=len(residual)):
        assignment = {**state, **dict(zip(residual, bits))}
        if all(assignment[n] == classical(e, assignment) for n, e in circuit.equations.items()):
            count += 1
            if count <= 3:
                report["witnesses"].append({n: assignment[n] for n in circuit.equations})
    report.update(exact=True, count=count, tested=2**len(residual))
    return report


def components(graph):
    """Tarjan's SCC partition; retain feedback components only."""
    index, low, stack, active, result = {}, {}, [], set(), []
    def visit(node):
        index[node] = low[node] = len(index)
        stack.append(node)
        active.add(node)
        for child in graph[node]:
            if child not in index:
                visit(child)
                low[node] = min(low[node], low[child])
            elif child in active:
                low[node] = min(low[node], index[child])
        if low[node] == index[node]:
            comp = []
            while True:
                child = stack.pop()
                active.remove(child)
                comp.append(child)
                if child == node:
                    break
            if len(comp) > 1 or node in graph[node]:
                result.append(sorted(comp))
    for node in graph:
        if node not in index:
            visit(node)
    return sorted(result)


def shortest_to(graph, start, targets):
    prev, queue = {start: None}, deque([start])
    while queue:
        node = queue.popleft()
        if node in targets:
            path = []
            while node is not None:
                path.append(node)
                node = prev[node]
            return list(reversed(path))
        for child in graph[node]:
            if child not in prev:
                prev[child] = node
                queue.append(child)
    raise AssertionError("unresolved signal lacks a feedback explanation")


def cycle_from(graph, start, group):
    """Shortest closed walk through this entry within its SCC, using actual edges."""
    prev, queue = {start: None}, deque([start])
    while queue:
        node = queue.popleft()
        for child in graph[node]:
            if child == start:
                path = [start]
                while node is not None:
                    path.append(node)
                    node = prev[node]
                return list(reversed(path))
            if child in group and child not in prev:
                prev[child] = node
                queue.append(child)
    raise AssertionError("feedback component has no cycle through its entry")


def conditions(circuit):
    """All maximal partial input assignments on which all completions construct."""
    names = circuit.inputs
    if len(names) > CONDITION_CAP:
        raise CircuitError(f"输入条件分析最多支持 {CONDITION_CAP} 个外部输入")
    rows = []
    accepted = set()
    for bits in product((0, 1), repeat=len(names)):
        inputs = dict(zip(names, bits))
        state, _ = propagate(circuit, inputs)
        unresolved = [n for n in circuit.equations if state[n] is None]
        rows.append({"inputs": inputs, "unresolved": unresolved})
        if not unresolved:
            accepted.add(bits)

    def covers_only_constructive(pattern):
        choices = [(0, 1) if b is None else (b,) for b in pattern]
        return all(bits in accepted for bits in product(*choices))

    # Start with the most general patterns. Every true cube contained by a
    # previously accepted cube is nonmaximal. All other true cubes are maximal.
    cubes = []
    patterns = product((None, 0, 1), repeat=len(names))
    for pattern in sorted(patterns, key=lambda t: sum(b is not None for b in t)):
        if any(all(x is None or x == y for x, y in zip(cube, pattern)) for cube in cubes):
            continue
        if covers_only_constructive(pattern):
            cubes.append(pattern)
    return {"inputs": names, "rows": rows, "maximal_constructive_conditions": [
        {n: b for n, b in zip(names, cube) if b is not None} for cube in cubes]}


def render_conditions(result):
    lines = ["逐输入向量的构造性"]
    for row in result["rows"]:
        outcome = "悬置 " + ", ".join(row["unresolved"]) if row["unresolved"] else "可构造"
        lines.append("  " + show_bits(row["inputs"]) + "  → " + outcome)
    lines.append("可构造的极大部分条件（列出的条件取并集）")
    if not result["maximal_constructive_conditions"]:
        lines.append("  无可构造向量")
    for cube in result["maximal_constructive_conditions"]:
        lines.append("  " + (show_bits(cube) if cube else "任意输入"))
    return "\n".join(lines)


def analysis(circuit, inputs, cap=MODEL_CAP):
    if set(inputs) != set(circuit.inputs) or any(b not in (0, 1) for b in inputs.values()):
        raise CircuitError("外部输入必须正好覆盖 " + (", ".join(circuit.inputs) or "空集"))
    if not 0 <= cap <= MODEL_CAP:
        raise CircuitError(f"枚举上限必须为 0 至 {MODEL_CAP}")
    state, rounds = propagate(circuit, inputs)
    graph = {n: sorted(value(e, state)[2]) for n, e in circuit.equations.items() if state[n] is None}
    loops = components(graph)
    loop_nodes = {n for group in loops for n in group}
    cycles = {}
    for members in loops:
        group = set(members)
        cycles.update({n: cycle_from(graph, n, group) for n in members})
    paths = {n: shortest_to(graph, n, loop_nodes) for n in graph}
    models = enumerate_models(circuit, state, cap)
    if not graph:
        classification = "constructive"
    elif not models["exact"]:
        classification = "unclassified"
    elif models["count"] == 0:
        classification = "inconsistent"
    elif models["count"] == 1:
        classification = "unique_suspended"
    else:
        classification = "multiple"
    return {"inputs": inputs, "classification": classification, "rounds": rounds,
            "values": {n: state[n] for n in circuit.equations}, "blockers": graph,
            "feedback_components": loops, "paths_to_feedback": paths,
            "cycles_by_entry": cycles, "models": models}


def show_bits(data):
    return "  ".join(f"{n}={'?' if b is None else b}" for n, b in data.items()) or "（无）"


def render(result):
    lines = ["输入  " + show_bits(result["inputs"]), "结论  " + LABEL[result["classification"]]]
    for i, events in enumerate(result["rounds"], 1):
        lines.append(f"第 {i} 轮")
        lines += [f"  {e['wire']}={e['bit']}  ← {e['reason']}" for e in events]
    lines += ["静止  无新增确定位", "线值  " + show_bits(result["values"])]
    for group in result["feedback_components"]:
        lines.append("反馈分量  " + ", ".join(group))
    for name, path in result["paths_to_feedback"].items():
        witness = path + result["cycles_by_entry"][path[-1]][1:]
        lines.append(f"  {name} 的未决端 {{{', '.join(result['blockers'][name])}}}  追至闭环 " + " → ".join(witness))
    m = result["models"]
    if m["exact"]:
        lines.append(f"经典解  {m['count']} 个（检查 {m['tested']} 种赋值，最多展示 3 个解）")
        lines.extend("  " + show_bits(w) for w in m["witnesses"])
    else:
        lines.append(f"经典穷举  尚有 {len(m['residual'])} 根未决线，超过上限 {m['cap']}，跳过")
    return "\n".join(lines)


def main():
    cli = argparse.ArgumentParser(description="同拍回路 · 分析一个瞬时布尔方程组")
    cli.add_argument("file", type=Path, help="UTF-8 .knot 文件")
    cli.add_argument("-i", "--input", action="append", metavar="NAME=BIT", default=[], help="为每个输入提供一位")
    cli.add_argument("--cap", type=int, default=MODEL_CAP, help=f"最多枚举多少根未决线，默认 {MODEL_CAP}")
    cli.add_argument("--conditions", action="store_true", help=f"扫描至多 {CONDITION_CAP} 个输入并提取可构造条件")
    cli.add_argument("--json", action="store_true", help="输出完整机器可读记录")
    args = cli.parse_args()
    try:
        circ = read_circuit(args.file.read_text(encoding="utf-8"))
        bits = {}
        for pair in args.input:
            name, _, raw = pair.partition("=")
            if raw not in ("0", "1") or name in bits:
                raise CircuitError(f"输入位格式无效或重复 {pair!r}")
            bits[name] = int(raw)
        if args.conditions:
            if bits or args.cap != MODEL_CAP:
                raise CircuitError("--conditions 扫描全体输入且只判断构造性，请移除 -i 和自定义 --cap")
            res = conditions(circ)
        else:
            res = analysis(circ, bits, args.cap)
    except (OSError, UnicodeError, CircuitError) as exc:
        cli.exit(2, f"错误：{exc}\n")
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render_conditions(res) if args.conditions else render(res))


if __name__ == "__main__":
    main()
