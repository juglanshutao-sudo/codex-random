"""Named tensor programs with an inspectable reverse pass."""
from dataclasses import dataclass
import re

import numpy as np


class ProgramError(ValueError):
    """An invalid graph, shape or numerical value."""


def contains_bool(value):
    if isinstance(value, (bool, np.bool_)):
        return True
    if isinstance(value, (list, tuple)):
        return any(contains_bool(item) for item in value)
    return False


def tensor(data, label):
    if contains_bool(data):
        raise ProgramError(f"{label} 含布尔值，需要有限实数")
    try:
        arr = np.asarray(data)
        if arr.dtype.kind not in "iuf" or not np.isfinite(arr).all():
            raise ValueError("需要有限实数")
        return arr.astype(np.float64)
    except (OverflowError, ValueError, TypeError) as exc:
        raise ProgramError(f"{label} 需要有限实数组成的矩形张量 ({exc})") from exc


def mapping(data, label):
    if not isinstance(data, dict):
        raise ProgramError(f"{label} 需要 JSON 对象")
    return data


def known_keys(data, allowed, label):
    extra = set(data) - set(allowed)
    if extra:
        raise ProgramError(f"{label} 出现未知字段 {sorted(extra)}")


def name_ok(name):
    return isinstance(name, str) and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", name)


def exact_shape(value, expected, label):
    if value.shape != expected:
        raise ProgramError(f"{label} 的形状是 {value.shape}，需要 {expected}")
    return value


@dataclass(frozen=True)
class Step:
    name: str
    op: str
    args: tuple
    axis: int | None = None


ARITY = {"add": 2, "sub": 2, "mul": 2, "sin": 1, "tanh": 1, "sum": 1}


def parse(data):
    mapping(data, "图")
    known_keys(data, ("inputs", "nodes", "output", "seed", "direction"), "图")
    inputs = {}
    for name, data_value in mapping(data.get("inputs"), "inputs").items():
        if not name_ok(name):
            raise ProgramError(f"非法输入名 {name!r}")
        inputs[name] = tensor(data_value, name)
    if not isinstance(data.get("nodes"), list):
        raise ProgramError("nodes 需要有序数组")
    known = set(inputs)
    steps = []
    for index, node in enumerate(data["nodes"]):
        mapping(node, f"nodes[{index}]")
        name, op, args = (node.get(k) for k in ("id", "op", "args"))
        if not name_ok(name) or name in known:
            raise ProgramError(f"nodes[{index}] 的 id 无效或重名 {name!r}")
        if not isinstance(op, str) or op not in ARITY:
            raise ProgramError(f"{name} 未知算子 {op!r}")
        known_keys(node, ("id", "op", "args", "axis") if op == "sum" else ("id", "op", "args"), name)
        if not isinstance(args, list) or len(args) != ARITY[op]:
            raise ProgramError(f"{name} 的 {op} 需要 {ARITY[op]} 个操作数")
        if any(not name_ok(arg) or arg not in known for arg in args):
            raise ProgramError(f"{name} 操作数必须引用前面定义的节点")
        axis = node.get("axis")
        if axis is not None and type(axis) is not int:
            raise ProgramError(f"{name} 的 axis 需要整数或 null")
        steps.append(Step(name, op, tuple(args), axis))
        known.add(name)
    output = data.get("output")
    if not name_ok(output) or output not in known:
        raise ProgramError("output 需要引用存在的节点")
    return inputs, steps, output


def forward(inputs, steps):
    values = dict(inputs)
    for step in steps:
        args = [values[name] for name in step.args]
        a = args[0]
        try:
            if step.op == "sum":
                if step.axis is not None and not -a.ndim <= step.axis < a.ndim:
                    raise ProgramError(f"{step.name} 的 axis={step.axis} 超出形状 {a.shape}")
                result = a.sum(axis=step.axis)
            elif step.op == "add":
                result = a + args[1]
            elif step.op == "sub":
                result = a - args[1]
            elif step.op == "mul":
                result = a * args[1]
            elif step.op == "sin":
                result = np.sin(a)
            else:
                result = np.tanh(a)
        except ProgramError:
            raise
        except (ValueError, FloatingPointError) as exc:
            raise ProgramError(f"{step.name} 的 {step.op} 计算失败，操作数形状 {[v.shape for v in args]} ({exc})") from exc
        values[step.name] = result
    return values


def local_contributions(step, values, bar):
    a = values[step.args[0]]
    op = step.op
    if op == "sum":
        expanded = np.expand_dims(bar, step.axis) if step.axis is not None else bar
        return [np.broadcast_to(expanded, a.shape)]
    if op == "add":
        return [bar, bar]
    if op == "sub":
        return [bar, -bar]
    if op == "mul":
        return [bar * values[step.args[1]], bar * a]
    if op == "sin":
        return [bar * np.cos(a)]
    # sech(x)^2 in a form that remains accurate when tanh(x) rounds to 1.
    e = np.exp(-np.abs(a))
    return [bar * (2 * e / (1 + e * e)) ** 2]


def fold_broadcast(raw, shape):
    missing = raw.ndim - len(shape)
    axes = list(range(missing))
    axes.extend(i + missing for i, size in enumerate(shape)
                if size == 1 and raw.shape[i + missing] != 1)
    return raw.sum(axis=tuple(axes), keepdims=True).reshape(shape), axes


def reverse(inputs, steps, output, values, seed, record=True):
    bars = {output: seed.copy()}
    trace = []
    for step in reversed(steps):
        if step.name not in bars:
            continue
        bar = bars[step.name]
        edges = []
        for slot, (parent, raw) in enumerate(zip(step.args, local_contributions(step, values, bar))):
            delta, axes = fold_broadcast(raw, values[parent].shape)
            before = bars.get(parent, np.zeros_like(values[parent]))
            bars[parent] = before + delta
            if record:
                edges.append(dict(slot=slot, parent=parent, raw=raw.tolist(), sum_axes=axes,
                                  delta=delta.tolist(), before=before.tolist(), after=bars[parent].tolist()))
        if record:
            trace.append(dict(node=step.name, op=step.op, bar=bar.tolist(), edges=edges))
    grads = {n: bars.get(n, np.zeros_like(x)) for n, x in inputs.items()}
    return trace, grads


def check_direction(inputs, steps, output, seed, grads, direction, h):
    given = mapping(direction, "direction")
    known_keys(given, inputs, "direction")
    tangent = {n: exact_shape(tensor(given[n], "direction."+n), x.shape, "direction."+n)
               if n in given else np.zeros_like(x) for n, x in inputs.items()}
    if not any(np.any(v) for v in tangent.values()):
        raise ProgramError("direction 至少需要一个非零分量")
    if not np.isfinite(h) or h <= 0:
        raise ProgramError("差分步长必须是正有限数")
    projections = []
    for sign in (1, -1):
        shifted = {n: x + sign * h * tangent[n] for n, x in inputs.items()}
        projections.append(forward(shifted, steps)[output])
    numerical = float(np.vdot(seed, (projections[0] - projections[1]) / (2 * h)))
    analytic = float(sum(np.vdot(grads[n], v) for n, v in tangent.items()))
    error = abs(numerical - analytic)
    limit = 1e-7 + 1e-5 * abs(numerical)
    if not all(np.isfinite([numerical, analytic, error, limit])):
        raise ProgramError("方向检查超出 float64 范围")
    return dict(direction={n: v.tolist() for n, v in tangent.items()}, step=h, reverse=analytic, centered=numerical, error=error, tolerance=limit, passed=error <= limit)


def jacobian_audit(inputs, steps, output, values, step_size):
    """Rows from reverse-mode basis seeds; columns from independent primal differences."""
    y = values[output]
    m = y.size
    n = sum(x.size for x in inputs.values())
    if m > 24 or n > 24 or m * n > 256:
        raise ProgramError(f"Jacobian 为 {m}×{n}，每侧最多 24 个坐标且总计最多 256 项")
    if not np.isfinite(step_size) or step_size <= 0:
        raise ProgramError("差分步长必须是正有限数")

    rows = [list(index) for index in np.ndindex(y.shape)]
    columns = [(name, index) for name, x in inputs.items() for index in np.ndindex(x.shape)]
    analytic = np.zeros((m, n))
    numerical = np.zeros_like(analytic)
    for i, index in enumerate(rows):
        seed = np.zeros_like(y)
        seed[tuple(index)] = 1
        _, grads = reverse(inputs, steps, output, values, seed, record=False)
        for j, (name, coordinate) in enumerate(columns):
            analytic[i, j] = grads[name][coordinate]

    spans = []
    for j, (name, index) in enumerate(columns):
        x = inputs[name]
        h = step_size * max(1., abs(x[index]))
        minus, plus = x.copy(), x.copy()
        minus[index] -= h
        plus[index] += h
        span = plus[index] - minus[index]
        if not np.isfinite(span) or span <= 0:
            raise ProgramError(f"{name}{index} 两个差分点在 float64 中不可区分或超界")
        lower = forward({**inputs, name: minus}, steps)[output]
        upper = forward({**inputs, name: plus}, steps)[output]
        numerical[:, j] = ((upper - lower) / span).ravel()
        spans.append(float(span))

    errors = np.abs(analytic - numerical)
    limits = 1e-7 + 1e-5 * np.abs(numerical)
    if not all(np.isfinite(a).all() for a in (analytic, numerical, errors, limits)):
        raise ProgramError("Jacobian 检查超出 float64 范围")
    failed = np.argwhere(errors > limits).tolist()
    worst = list(map(int, np.unravel_index(errors.argmax(), errors.shape))) if errors.size else None
    return dict(shape=[m, n], rows=rows, columns=[dict(input=k, index=list(i)) for k, i in columns],
                relative_step=step_size, spans=spans, reverse=analytic.tolist(), centered=numerical.tolist(),
                max_error=float(errors.max(initial=0)), worst=worst, failed=failed, passed=not failed)


def run(data, step_size=1e-5, jacobian=False):
    inputs, steps, output = parse(data)
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        try:
            values = forward(inputs, steps)
            if "seed" not in data and values[output].shape:
                raise ProgramError(f"输出形状 {values[output].shape}，需要同形状 seed")
            seed = exact_shape(tensor(data.get("seed", 1), "seed"), values[output].shape, "seed")
            trace, grads = reverse(inputs, steps, output, values, seed)
            check = (check_direction(inputs, steps, output, seed, grads, data["direction"], step_size)
                     if "direction" in data else None)
            audit = jacobian_audit(inputs, steps, output, values, step_size) if jacobian else None
        except FloatingPointError as exc:
            raise ProgramError(f"计算超出 float64 范围 ({exc})") from exc
    report = dict(output=output, seed=seed.tolist(),
                forward=[dict(node=n, shape=list(x.shape), value=x.tolist()) for n, x in values.items()],
                trace=trace, gradients={n: v.tolist() for n, v in grads.items()}, check=check)

    if jacobian:
        report["jacobian"] = audit
    return report
