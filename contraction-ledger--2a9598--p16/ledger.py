"""具名轴 Einstein 求和和逐步成本账。Python 3.10+，标准库。"""
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, product
import json
from math import prod
import re

from planner import MAX_EXACT_OPERANDS, schedule, search


MAX_ELEMENTS = 250_000
MAX_OPERANDS = 32
NUMBER = re.compile(r"[+-]?[0-9]+(?:/[0-9]+|\.[0-9]+)?")
SLOTS = ("expression", "operands")


class LedgerError(ValueError):
    """输入或证书无法按标明的约定解释。"""


def scalar(raw):
    if type(raw) is int:
        return raw
    if isinstance(raw, str) and NUMBER.fullmatch(raw):
        try:
            if "/" in raw:
                numerator, denominator = raw.split("/")
                value = Fraction(int(Decimal(numerator)), int(Decimal(denominator)))
            else:
                value = Fraction(Decimal(raw))
        except (ValueError, ZeroDivisionError) as error:
            raise LedgerError(f"无效有理数 {raw!r}") from error
        return value.numerator if value.denominator == 1 else value
    raise LedgerError("values 必须是整数或带引号的分数/有限小数，例如 3、\"-2/7\" 或 \"0.125\"")


def wire(value):
    # A fixed threshold keeps certificates identical across Python runtimes.
    # Decimal(int) is exact and does not change the interpreter's input limits.
    numerator, denominator = value.numerator, value.denominator
    if denominator == 1:
        return numerator if abs(numerator) < 10**640 else str(Decimal(numerator))
    return f"{Decimal(numerator)}/{Decimal(denominator)}"


def encoded(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


@dataclass(frozen=True)
class Term:
    name: str
    axes: str
    shape: tuple
    values: tuple

    def read(self, indices):
        offset = 0
        for label, size in zip(self.axes, self.shape):
            offset = offset * size + indices[label]
        return self.values[offset]

    def description(self):
        return {"id": self.name, "axes": self.axes, "shape": list(self.shape)}


def volume(axes, dims):
    return prod(dims[a] for a in axes)


def check_volume(n, where):
    if n > MAX_ELEMENTS:
        raise LedgerError(f"{where} 为 {n}，超过教学版枚举上限 {MAX_ELEMENTS}")


def coordinates(axes, dims):
    sizes = [dims[a] for a in axes]
    if 0 in sizes:
        return iter(())
    return product(*(range(n) for n in sizes))


def parse(problem):
    if not isinstance(problem, dict) or set(problem) != set(SLOTS):
        raise LedgerError("题目对象须含 expression 和 operands 两项")
    expression = problem["expression"]
    if not isinstance(expression, str):
        raise LedgerError("expression 必须是字符串")
    expression = "".join(expression.split())
    if not re.fullmatch(r"[a-zA-Z,]*->[a-zA-Z]*", expression):
        raise LedgerError("请用单个英文字母标记每个轴，并以 -> 明确输出指标")
    left, output = expression.split("->")
    labels = left.split(",")
    if len(labels) > MAX_OPERANDS:
        raise LedgerError(f"最多支持 {MAX_OPERANDS} 个操作数")
    raws = problem["operands"]
    if not isinstance(raws, list) or len(raws) != len(labels):
        raise LedgerError(f"表达式需要 {len(labels)} 个操作数")
    if len(set(output)) != len(output):
        raise LedgerError("输出指标不能重复")
    dims, terms = {}, []
    for i, (axes, raw) in enumerate(zip(labels, raws)):
        name = f"A{i}"
        if not isinstance(raw, dict) or set(raw) != {"shape", "values"}:
            raise LedgerError(f"{name} 须含 shape 和 values")
        shape, values = raw["shape"], raw["values"]
        if not isinstance(shape, list) or len(shape) != len(axes):
            raise LedgerError(f"{name} 的 shape 应与 {axes!r} 的 {len(axes)} 个轴对应")
        for label, size in zip(axes, shape):
            if type(size) is not int or size < 0:
                raise LedgerError(f"{name} 的轴 {label} 需要非负整数长度")
            check_volume(size, f"{name} 的轴 {label} 长度")
            if dims.setdefault(label, size) != size:
                raise LedgerError(f"{name} 的轴 {label} 长度为 {size}，此前为 {dims[label]}")
        cells = prod(shape)
        check_volume(cells, f"{name} 元素数")
        if not isinstance(values, list) or len(values) != cells:
            raise LedgerError(f"{name} 的 values 需要 {cells} 个行主序元素")
        try:
            data = tuple(map(scalar, values))
        except LedgerError as error:
            raise LedgerError(f"{name}: {error}") from error
        terms.append(Term(name, axes, tuple(shape), data))
    for label in output:
        if label not in dims:
            raise LedgerError(f"输出轴 {label} 没有出现在输入")
    check_volume(volume(dims, dims), "独立核对的全局指派数")
    check_volume(volume(output, dims), "输出元素数")
    return expression, output, dims, terms


def stage(active, selection, output, dims):
    operands = [active[i] for i in selection]
    outside = [factor for i, factor in enumerate(active) if i not in selection]
    union = "".join(dict.fromkeys("".join(t.axes for t in operands)))
    needed = set(output + "".join(t.axes for t in outside))
    keep = "".join(a for a in union if a in needed) if outside else output
    drop = "".join(a for a in union if a not in keep)
    kept_by = {a: [t.name for t in outside if a in t.axes] for a in keep}
    out_size, group = volume(keep, dims), volume(drop, dims)
    return {
        "inputs": [t.description() for t in operands],
        "keep": keep, "reduce": drop,
        "remaining_users": {a: users for a, users in kept_by.items() if users},
        "shape": [dims[a] for a in keep], "elements": out_size,
        "terms_per_element": group,
        "multiply": out_size * group * (len(operands) - 1),
        "add": out_size * max(0, group - 1),
        "live_elements": sum(len(t.values) for t in active) + out_size,
    }


def contract(terms, step, dims, name):
    keep, drop = step["keep"], step["reduce"]
    check_volume(step["elements"], f"{name} 元素数")
    check_volume(step["elements"] * step["terms_per_element"], f"{name} 枚举规模")
    result = []
    for output_key in coordinates(keep, dims):
        indices = dict(zip(keep, output_key))
        total = None
        for reduction_key in coordinates(drop, dims):
            indices.update(zip(drop, reduction_key))
            value = terms[0].read(indices)
            if len(terms) == 2:
                value *= terms[1].read(indices)
            total = value if total is None else total + value
        result.append(0 if total is None else total)
    return Term(name, keep, tuple(step["shape"]), tuple(result))


def execute(terms, output, dims, strategy, selected_pairs=None):
    active, steps = list(terms), []
    while len(active) > 1 or not steps:
        if len(active) == 1:
            choices = [(0,)]
        elif selected_pairs is not None:
            choices = [selected_pairs[len(steps)]]
        elif strategy == "left":
            choices = [(0, 1)]
        else:
            choices = combinations(range(len(active)), 2)
        best = None
        for indices in choices:
            s = stage(active, indices, output, dims)
            cost = (s["multiply"] + s["add"], s["elements"], indices)
            if best is None or cost < best:
                best, selected, chosen = cost, indices, s
        name = f"T{len(steps)}"
        merged = contract([active[i] for i in selected], chosen, dims, name)
        chosen["id"] = name
        steps.append(chosen)
        active[selected[0]] = merged
        if len(selected) == 2:
            del active[selected[1]]
    totals = {
        "multiply": sum(s["multiply"] for s in steps),
        "add": sum(s["add"] for s in steps),
        "peak_intermediate": max((s["elements"] for s in steps[:-1]), default=0),
        "largest_result": max(s["elements"] for s in steps),
        "peak_live": max(s["live_elements"] for s in steps),
    }
    return active[0].values, {"steps": steps, "totals": totals}


def direct_sum(terms, output, dims):
    """独立基准。逐个全局指派，直接向最终输出桶累加；不用局部路径和 Term.read。"""
    buckets = [0] * volume(output, dims)
    axes = sorted(dims)
    position = {a: i for i, a in enumerate(axes)}
    layouts = [[(position[a], size) for a, size in zip(t.axes, t.shape)] for t in terms]
    assignments = 0
    for indices in coordinates(axes, dims):
        value = None
        for term, layout in zip(terms, layouts):
            cell = 0
            for p, size in layout:
                cell = size * cell + indices[p]
            item = term.values[cell]
            value = item if value is None else value * item
        target = 0
        for a in output:
            target = target * dims[a] + indices[position[a]]
        buckets[target] += value
        assignments += 1
    return tuple(buckets), assignments


def wrap_certificate(expression, output, dims, terms, paths, reference, assignments, schema, wire_value=wire):
    canonical = {"expression": expression, "operands": [
        {"shape": list(t.shape), "values": list(map(wire_value, t.values))} for t in terms
    ]}
    return {
        "schema": schema, "expression": expression,
        "input_sha256": sha256(encoded(canonical).encode("utf-8")).hexdigest(),
        "dimensions": dims, "paths": paths,
        "result": {"axes": output, "shape": [dims[a] for a in output], "values": list(map(wire_value, reference))},
        "oracle": {"method": "global-index-sum", "assignments": assignments, "exact_match": True},
    }


def compare(problem):
    """执行 left、greedy 与全局枚举，返回格式 1 证书。"""
    return comparison_certificate(problem, wire)


def comparison_certificate(problem, wire_value):
    expression, output, dims, terms = parse(problem)
    reference, assignments = direct_sum(terms, output, dims)
    paths = {}
    for strategy in ("left", "greedy"):
        values, paths[strategy] = execute(terms, output, dims, strategy)
        if values != reference:
            raise ArithmeticError(f"{strategy} 与独立求和不一致")
    return wrap_certificate(expression, output, dims, terms, paths, reference, assignments,
                            "contraction-ledger/1", wire_value)


def optimize(problem, *, max_intermediate=None):
    """给定单个非最终中间张量上限，全局最小化实际标量乘加总数。"""
    if max_intermediate is not None and (type(max_intermediate) is not int or max_intermediate < 0):
        raise LedgerError("中间元素上限需要非负整数")
    expression, output, dims, terms = parse(problem)
    if len(terms) > MAX_EXACT_OPERANDS:
        raise LedgerError(f"精确搜索最多支持 {MAX_EXACT_OPERANDS} 个操作数；可用 compare 比较基础路径")
    plan, stats = search([t.axes for t in terms], output, dims, max_intermediate, MAX_ELEMENTS)
    if plan is None:
        raise LedgerError("在指定中间元素上限及逐步枚举上限内，没有可执行的二叉收缩路径")
    pairs = schedule(plan.tree, len(terms))
    values, path = execute(terms, output, dims, "optimal", pairs)
    totals = path["totals"]
    if (totals["multiply"] + totals["add"], totals["peak_intermediate"]) != (plan.operations, plan.peak):
        raise ArithmeticError("最优计划的成本与逐步执行账不一致")
    reference, assignments = direct_sum(terms, output, dims)
    if values != reference:
        raise ArithmeticError("最优路径与独立求和不一致")
    cert = wrap_certificate(expression, output, dims, terms, {"optimal": path}, reference, assignments,
                            "contraction-ledger/2")
    cert["optimizer"] = {
        "method": "binary-subset-dp", "objective": ["multiply+add", "peak_intermediate"],
        "max_intermediate": max_intermediate, "tree": plan.tree,
        "operations": plan.operations, "peak_intermediate": plan.peak, **stats,
    }
    return cert


def verify(problem, certificate):
    """按证书格式重算。格式 1 亦接受 V1 原有的大整数 JSON 编码。"""
    if not isinstance(certificate, dict):
        raise LedgerError("证书必须是 JSON 对象")
    schema = certificate.get("schema")
    if schema == "contraction-ledger/2":
        options = certificate.get("optimizer")
        if not isinstance(options, dict):
            raise LedgerError("证书缺少精确搜索参数")
        expected = optimize(problem, max_intermediate=options.get("max_intermediate"))
    elif schema == "contraction-ledger/1":
        expected = compare(problem)
        # V1 wrote every integer as a JSON number; V2 introduced canonical large decimal strings.
        # Only perform the legacy recomputation when the input digest or result encoding differs.
        if (expected["input_sha256"], expected["result"]) != (certificate.get("input_sha256"), certificate.get("result")):
            def historical_wire(value):
                return value.numerator if value.denominator == 1 else str(value)
            try:
                old = comparison_certificate(problem, historical_wire)
                if encoded(old) == encoded(certificate):
                    return True
            except ValueError:
                pass
    else:
        raise LedgerError("未知证书格式")
    if encoded(expected) != encoded(certificate):
        raise LedgerError("证书与本题重新计算的结果、路径、成本或输入指纹不符")
    return True
