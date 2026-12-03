"""不可信的有界构造器。每个答案随后须经过 kernel.prove。"""
from itertools import combinations
from kernel import balance, obstruction
from syntax import ONE, term


class WorkLimit(Exception):
    pass


class Search:
    def __init__(self, problem, depth, work):
        self.problem, self.depth, self.limit = problem, depth, work
        self.visits = self.splits = self.counter = 0
        self.hit_depth = False
        self.reserved = set(problem.linear) | set(problem.keep)

    def tick(self, split=False):
        if self.visits + self.splits >= self.limit:
            raise WorkLimit
        if split:
            self.splits += 1
        else:
            self.visits += 1

    def fresh(self):
        while True:
            self.counter += 1
            name = f"v_{self.counter}"
            if name not in self.reserved:
                return name

    def partitions(self, ctx):
        names = list(ctx)
        for size in range(len(names) + 1):
            for selected in combinations(names, size):
                self.tick(split=True)
                left = {k: ctx[k] for k in selected}
                yield left, {k: ctx[k] for k in names if k not in left}

    def derive(self, goal, ctx, depth):
        self.tick()
        if depth < 0:
            self.hit_depth = True
            return None
        if len(ctx) == 1:
            name, ty = next(iter(ctx.items()))
            if ty == goal:
                return term("var", name)
        persistent = self.problem.keep
        if not ctx:
            if goal == ONE:
                return term("unit")
            for name, ty in persistent.items():
                if ty == goal:
                    return term("var", name)

        def child(g, c):
            return self.derive(g, c, depth - 1)

        # 可逆左规则先拆库存；每个替身均在证书中有显式消去节点。
        for name, ty in ctx.items():
            rest = {k: v for k, v in ctx.items() if k != name}
            if ty == ONE:
                body = child(goal, rest)
                return term("drop1", term("var", name), body) if body else None
            if ty.op == "*":
                x, y = self.fresh(), self.fresh()
                body = child(goal, rest | {x: ty.left, y: ty.right})
                return term("split", term("var", name), x, y, body) if body else None

        if goal.op == "-o":
            x = self.fresh()
            body = child(goal.right, ctx | {x: goal.left})
            if body:
                return term("fun", x, goal.left, body)

        functions = [(name, ty) for name, ty in (ctx | persistent).items() if ty.op == "-o"]
        # 目标恰是结论时可直接应用，省掉 cut。
        for name, ty in functions:
            if ty.right == goal:
                arg = child(ty.left, {k: v for k, v in ctx.items() if k != name})
                if arg:
                    return term("app", term("var", name), arg)

        if goal.op == "*":
            for left, right in self.partitions(ctx):
                a = child(goal.left, left)
                if a:
                    b = child(goal.right, right)
                    if b:
                        return term("pair", a, b)

        # 一般蕴含左规则：一半上下文供参数，另一半与结果绑定供后续证明。
        for name, ty in functions:
            rest = {k: v for k, v in ctx.items() if k != name}
            for arg_ctx, continuation in self.partitions(rest):
                arg = child(ty.left, arg_ctx)
                if arg:
                    x = self.fresh()
                    body = child(goal, continuation | {x: ty.right})
                    if body:
                        return term("bind", term("app", term("var", name), arg), x, body)

        for name, ty in persistent.items():
            if ty.op == "*":
                x, y = self.fresh(), self.fresh()
                body = child(goal, ctx | {x: ty.left, y: ty.right})
                if body:
                    return term("split", term("var", name), x, y, body)
        return None

    def run(self):
        atoms = set(balance(self.problem.goal))
        for ty in self.problem.linear.values():
            atoms.update(balance(ty))
        for atom in sorted(atoms):
            cert = obstruction(self.problem, atom)
            if cert:
                return "REFUTED", cert
        try:
            proof = self.derive(self.problem.goal, self.problem.linear, self.depth)
        except WorkLimit:
            return "UNKNOWN", "达到工作预算"
        if proof:
            return "PROVED", proof
        return "UNKNOWN", "达到深度界" if self.hit_depth else "当前策略已穷尽候选"
