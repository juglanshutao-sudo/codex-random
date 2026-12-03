"""模素数幂有限根树生成器。系数按常数项在先排列。"""


from collections import deque

from format_io import COVER_FORMAT, FORMAT, checked_problem


def value_mod(coeff, x, modulus):
    result = 0
    for a in reversed(coeff):
        result = (result * x + a) % modulus
    return result


def lift_rule(coeff, p, level, root):
    modulus = p**level
    residue = value_mod(coeff, root, p*modulus)
    q, remainder = divmod(residue, modulus)
    if remainder:
        raise ValueError("父节点不是当前模数的根")
    derivative = [i * coeff[i] for i in range(1, len(coeff))]
    d = value_mod(derivative, root, p)
    witness = {"level": level, "root": root, "q": q, "d": d}
    if d:
        digit = -q * pow(d, -1, p) % p
        first = root + digit * modulus
        witness.update(kind="unique", digit=digit)
        return witness, range(first, first + modulus, modulus)
    if q:
        witness["kind"] = "dead"
        return witness, range(root, root, modulus)
    witness["kind"] = "all"
    return witness, range(root, root + modulus*p, modulus)


def new(problem, *, strategy="tree"):
    """程序接口保留逐树默认值，命令行默认传 auto。"""
    problem = checked_problem(problem)
    if strategy not in ("auto", "tree"):
        raise ValueError("未知的求解策略")
    if strategy == "auto":
        modulus = problem["prime"]**problem["exponent"]
        coeff = problem["coefficients"]
        # d+1 个连续取值相同，即所有正阶有限差分在目标模数下为零。
        if all(value_mod(coeff, x, modulus) == coeff[0] % modulus for x in range(1,len(coeff))):
            return {"format":COVER_FORMAT, "problem":problem, "status":"partial",
                    "coverage":None, "root_count":None, "families":[]}
    return {"format": FORMAT, "problem": problem, "status": "partial",
            "seed_cursor": 0, "seeds": [], "branches": [], "frontier": [], "families": []}


def advance(state, budget):
    """给受信任或已经 verify 的状态增加工作量。每一单位扫一个种子或展开一个父根。"""
    if type(budget) is not int or budget < 0:
        raise ValueError("预算必须为非负整数")
    spec = state["problem"]
    c, p, e = spec["coefficients"], spec["prime"], spec["exponent"]
    if state["format"] == COVER_FORMAT:
        if budget and state["status"] == "partial":
            modulus = p**e
            residue = c[0] % modulus
            first_empty = None
            if residue:
                reduced = residue
                first_empty = 1
                while reduced % p == 0:
                    reduced //= p
                    first_empty += 1
            state.update(status="complete", coverage={"residue":residue, "first_empty_level":first_empty},
                         root_count=0 if residue else modulus,
                         families=[] if residue else [[0,1,modulus]])
        return state
    queue = deque(state["frontier"])

    def enqueue(level, first, step, count):
        if level == e:
            state["families"].append([first, step, count])
        else:
            queue.append([level, first, step, count])

    while budget and state["seed_cursor"] < p:
        r = state["seed_cursor"]
        if value_mod(c, r, p) == 0:
            state["seeds"].append(r)
            enqueue(1, r, 1, 1)
        state["seed_cursor"] += 1
        budget -= 1
    while budget and queue:
        level, root, step, count = queue.popleft()
        if count > 1:
            queue.appendleft([level, root+step, step, count-1])
        witness, children = lift_rule(c, p, level, root)
        state["branches"].append(witness)
        if children:
            enqueue(level+1, children.start, children.step, len(children))
        budget -= 1
    state["frontier"] = list(queue)
    state["status"] = "complete" if state["seed_cursor"] == p and not queue else "partial"
    return state
