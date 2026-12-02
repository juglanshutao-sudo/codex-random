"""Explicit-control call-by-need and call-by-name machine."""
from dataclasses import dataclass
from language import MAX_BITS, OPS

MAX_CELLS = 50000


@dataclass
class Env:
    frame: dict
    parent: object = None

    def lookup(self, name):
        env = self
        while name not in env.frame:
            env = env.parent
        return env.frame[name]


@dataclass
class Closure:
    param: str
    param_site: tuple
    body: object
    env: Env
    site: tuple


@dataclass
class Cell:
    name: str
    site: tuple
    rhs: object
    env: Env
    state: str = "suspended"
    value: object = None
    forces: int = 0
    evaluations: int = 0
    hits: int = 0


class Halt(Exception):
    def __init__(self, kind, message, site, **details):
        self.error = dict(kind=kind, message=message, site=site, **details)


def printable(value):
    if isinstance(value, Closure):
        return {"type": "function", "parameter": value.param, "site": value.site}
    return value


class Machine:
    def __init__(self, strategy, budget, trace_limit):
        self.strategy = strategy
        self.budget = budget
        self.trace_limit = trace_limit
        self.steps = self.events = self.demands = 0
        self.heap, self.trace, self.active = [], [], []
        self.probes = {}

    def event(self, kind, site, **fields):
        self.events += 1
        if len(self.trace) < self.trace_limit:
            self.trace.append(dict(step=self.steps, event=kind, site=site,
                                   active=self.active[-1][1] if self.active else None, **fields))

    def alloc(self, name, site, rhs, env):
        address = len(self.heap)
        if address >= MAX_CELLS:
            raise Halt("resource", "heap limit reached", site, limit=MAX_CELLS)
        self.heap.append(Cell(name, site, rhs, env))
        self.event("alloc", site, cell=address, name=name, rhs=rhs.site)
        return address

    def execute(self, expr):
        env = Env({})
        stack = []
        value = None
        site = expr.site
        while True:
            if expr is not None:
                site = expr.site
            elif stack:
                site = stack[-1][1]
            if self.steps == self.budget:
                raise Halt("budget", "evaluation budget exhausted", site,
                           next="evaluate" if expr is not None else (stack[-1][0] if stack else "halt"))
            self.steps += 1
            if expr is not None:
                tag, args = expr.tag, expr.args
                expr = None
                if tag == "int":
                    value = args[0]
                elif tag == "fn":
                    value = Closure(*args, env, site)
                elif tag == "var":
                    address = env.lookup(args[0])
                    cell = self.heap[address]
                    cell.forces += 1
                    self.demands += 1
                    demand = self.demands
                    self.event("force", site, cell=address, demand=demand, state=cell.state)
                    if cell.state == "evaluating":
                        addresses = [a for a, _ in self.active]
                        witness = addresses[addresses.index(address):] + [address]
                        raise Halt("cycle", "re-entered evaluating binding", site,
                                   witness=witness, demand=demand)
                    if cell.state == "evaluated":
                        cell.hits += 1
                        value = cell.value
                        self.event("hit", site, cell=address, demand=demand)
                    else:
                        cell.evaluations += 1
                        cell.state = "evaluating"
                        self.active.append((address, demand))
                        stack.append(("finish", site, address, demand))
                        expr, env = cell.rhs, cell.env
                elif tag == "letrec":
                    bindings, body = args
                    env = Env({}, env)
                    for key, bind_site, rhs in bindings:
                        env.frame[key] = self.alloc(key, bind_site, rhs, env)
                    expr = body
                elif tag == "apply":
                    operator, argument = args
                    stack.append(("apply", site, argument, env))
                    expr = operator
                elif tag == "if0":
                    test, yes, no = args
                    stack.append(("branch", site, yes, no, env))
                    expr = test
                elif tag in OPS:
                    left, right = args
                    stack.append(("left", site, tag, right, env))
                    expr = left
                elif tag == "probe":
                    label, expr = args
                    self.probes[label] = self.probes.get(label, 0) + 1
                    self.event("probe", site, label=label)
                continue
            if not stack:
                return printable(value)
            action, site, *fields = stack.pop()
            if action == "finish":
                address, demand = fields
                cell = self.heap[address]
                if self.strategy == "need":
                    cell.value = value
                    cell.state = "evaluated"
                    cell.rhs = cell.env = None
                else:
                    cell.state = "suspended"
                self.event("finish", site, cell=address, demand=demand, state=cell.state)
                self.active.pop()
            elif action == "apply":
                if not isinstance(value, Closure):
                    raise Halt("type", "application requires a function", site)
                argument, caller = fields
                address = self.alloc(value.param, value.param_site, argument, caller)
                env = Env({value.param: address}, value.env)
                expr = value.body
            else:
                if not isinstance(value, int):
                    raise Halt("type", "integer operand required", site)
                if action == "branch":
                    yes, no, env = fields
                    expr = yes if value == 0 else no
                    self.event("branch", site, choice="zero" if value == 0 else "nonzero")
                elif action == "left":
                    op, expr, env = fields
                    stack.append(("right", site, op, value))
                else:
                    op, left = fields
                    if op == "+":
                        value = left + value
                    elif op == "-":
                        value = left - value
                    elif op == "*":
                        value = left * value
                    elif value == 0:
                        raise Halt("arithmetic", "division by zero", site)
                    else:
                        value = left // value
                    if value.bit_length() > MAX_BITS:
                        raise Halt("resource", "integer exceeds 4096 bits", site)

    def run(self, expr):
        error = result = None
        try:
            result = self.execute(expr)
        except Halt as halt:
            error = halt.error
            error["path"] = [{"cell": a, "demand": d} for a, d in self.active]
            self.event("stop", error["site"], reason=error["kind"])
        return dict(strategy=self.strategy, status=error["kind"] if error else "ok",
                    result=result, error=error, steps=self.steps, budget=self.budget, probes=self.probes,
                    cells=[dict(id=i, name=c.name, site=c.site, state=c.state, forces=c.forces,
                                evaluations=c.evaluations, hits=c.hits) for i, c in enumerate(self.heap)],
                    trace=self.trace, omitted_events=self.events - len(self.trace))
