"""可信的重放内核。只从已给证明项推断类型及线性资源来源。"""
from collections import Counter
from dataclasses import dataclass
from syntax import ONE, LedgerError, arrow, tensor, display, parse_term

FORMAT = "once-ledger/1"


@dataclass
class Judgement:
    ty: object
    used: dict      # 绑定身份 -> 叶子位置；合并时可同时报告双花的两处
    tree: dict


def infer(t, scope, path="root"):
    def fail(msg):
        raise LedgerError(f"{t.loc}  {path}  {msg}")

    def child(expr, index, env=scope):
        return infer(expr, env, f"{path}.{index}")

    def finish(rule, ty, used, children=(), **extra):
        tree = {"rule": rule, "type": str(ty), "linear": sorted(used),
                "children": [j.tree for j in children], **extra}
        return Judgement(ty, used, tree)

    def merged(left, right):
        overlap = left.keys() & right.keys()
        if overlap:
            key = min(overlap)
            fail(f"重复消费 {key}，首次在 {left[key]}，再次在 {right[key]}")
        return left | right

    def extend(names, types):
        env = dict(scope)
        ids = []
        for name, ty in zip(names, types):
            if name in env:
                fail(f"重复绑定或遮蔽 {name}")
            uid = f"{name}@{path}"
            env[name] = (ty, uid)
            ids.append(uid)
        return env, ids

    def discharge(body, ids):
        external = dict(body.used)
        for uid in ids:
            if uid not in external:
                fail(f"局部资源未消费 {uid}")
            del external[uid]
        return external

    a = t.args
    if t.op == "var":
        name, = a
        if name not in scope:
            fail(f"未声明的资源 {name}")
        ty, uid = scope[name]
        if uid is None:
            return finish("keep", ty, {}, name=name)
        return finish("id", ty, {uid: f"{t.loc} {path}"}, name=name)
    if t.op == "unit":
        return finish("1-I", ONE, {})
    if t.op in ("pair", "app", "drop1"):
        left, right = child(a[0], 0), child(a[1], 1)
        used = merged(left.used, right.used)
        if t.op == "pair":
            return finish("*-I", tensor(left.ty, right.ty), used, (left, right))
        if t.op == "drop1":
            if left.ty != ONE:
                fail(f"单位消去需要 1，实际为 {left.ty}")
            return finish("1-E", right.ty, used, (left, right))
        if left.ty.op != "-o" or left.ty.left != right.ty:
            fail(f"函数应用不匹配，函数为 {left.ty}，参数为 {right.ty}")
        return finish("-o-E", left.ty.right, used, (left, right))
    if t.op == "fun":
        name, domain, body = a
        env, ids = extend([name], [domain])
        b = child(body, 0, env)
        return finish("-o-I", arrow(domain, b.ty), discharge(b, ids), (b,), bind=ids)
    if t.op in ("split", "bind"):
        value = child(a[0], 0)
        if t.op == "split":
            if value.ty.op != "*":
                fail(f"张量消去需要 A * B，实际为 {value.ty}")
            env, ids = extend(a[1:3], [value.ty.left, value.ty.right])
        else:
            env, ids = extend(a[1:2], [value.ty])
        body = child(a[-1], 1, env)
        used = merged(value.used, discharge(body, ids))
        return finish("*-E" if t.op == "split" else "cut", body.ty, used,
                      (value, body), bind=ids)
    fail(f"未知证明项 {t.op}")


def prove(problem, proof):
    scope = {n: (ty, n) for n, ty in problem.linear.items()}
    scope.update({n: (ty, None) for n, ty in problem.keep.items()})
    j = infer(proof, scope)
    if j.ty != problem.goal:
        raise LedgerError(f"{proof.loc}  root  目标为 {problem.goal}，给定证明得到 {j.ty}")
    unused = sorted(problem.linear.keys() - j.used.keys())
    if unused:
        raise LedgerError(f"{proof.loc}  root  初始资源未消费 {', '.join(unused)}")
    return {"format": FORMAT, "statement": problem.digest(), "kind": "proof",
            "term": display(proof), "tree": j.tree}


def balance(ty):
    """自由阿贝尔群上的像。保留蕴含参数的负号。"""
    if ty == ONE:
        return Counter()
    if ty.left is None:
        return Counter({ty.op: 1})
    left = balance(ty.left)
    right = balance(ty.right)
    if ty.op == "-o":
        right.subtract(left)
        return right
    left.update(right)
    return left


def obstruction(problem, atom):
    def weight(ty):
        return balance(ty)[atom]

    if any(weight(ty) for ty in problem.keep.values()):
        return None
    stock = sum(weight(ty) for ty in problem.linear.values())
    goal = weight(problem.goal)
    if stock == goal:
        return None
    return {"format": FORMAT, "kind": "obstruction", "statement": problem.digest(),
            "atom": atom, "stock_weight": stock, "goal_weight": goal}


def weighted_obstruction(problem, weights):
    if not isinstance(weights, dict) or not weights:
        return None
    if any(type(value) is not int or value == 0 for value in weights.values()):
        return None
    atoms = set()
    def evaluate(ty):
        counts = balance(ty)
        atoms.update(counts)
        return sum(count * weights.get(atom, 0) for atom, count in counts.items())

    persistent = {name: evaluate(ty) for name, ty in problem.keep.items()}
    linear = {name: evaluate(ty) for name, ty in problem.linear.items()}
    goal = evaluate(problem.goal)
    stock = sum(linear.values())
    if weights.keys() - atoms or any(persistent.values()) or stock == goal:
        return None
    return {"format": FORMAT, "kind": "weighted-obstruction", "statement": problem.digest(),
            "weights": weights, "persistent_weights": persistent, "linear_weights": linear,
            "stock_weight": stock, "goal_weight": goal}


def replay(problem, cert):
    if not isinstance(cert, dict) or cert.get("format") != FORMAT:
        raise LedgerError("未知证书格式")
    if cert.get("statement") != problem.digest():
        raise LedgerError("证书指纹与待验声明不符")
    if cert.get("kind") == "proof" and isinstance(cert.get("term"), str):
        rebuilt = prove(problem, parse_term(cert["term"]))
    elif cert.get("kind") == "obstruction" and isinstance(cert.get("atom"), str):
        rebuilt = obstruction(problem, cert["atom"])
    elif cert.get("kind") == "weighted-obstruction":
        rebuilt = weighted_obstruction(problem, cert.get("weights"))
    else:
        raise LedgerError("证书种类或载荷无效")
    # 用精确 JSON 比较排除 False == 0、1 == 1.0 等 Python 宽松等价。
    import json
    canonical = lambda x: json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False)
    if rebuilt is None or canonical(rebuilt) != canonical(cert):
        raise LedgerError("重建的推导或守恒见证与证书不符")
    return rebuilt


def tree_text(node, prefix="", branch=""):
    names = ", ".join(node["linear"]) or "∅"
    info = f"  {node['name']}" if "name" in node else ""
    line = f"{prefix}{branch}{node['rule']}{info}  [{names}] ⊢ {node['type']}"
    rows = [line]
    for i, item in enumerate(node["children"]):
        tail = i == len(node["children"]) - 1
        indent = prefix + ("   " if branch == "└─ " else "│  " if branch else "")
        rows.extend(tree_text(item, indent, "└─ " if tail else "├─ "))
    return rows
