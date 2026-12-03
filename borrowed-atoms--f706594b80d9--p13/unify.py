"""Rule-based nominal unification on finite trees (Urban–Pitts–Gabbay)."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from syntax import Abs, App, Atom, Goal, Perm, Term, Var, compose, inverse, show, swap, variables


def act(p: Perm, t: Term) -> Term:
    if not p:
        return t
    rename = dict(p)
    if isinstance(t, Atom):
        return Atom(rename.get(t.name, t.name))
    if isinstance(t, Abs):
        return Abs(rename.get(t.binder, t.binder), act(p, t.body))
    if isinstance(t, App):
        return App(t.name, tuple(act(p, x) for x in t.args))
    return Var(t.name, compose(p, t.perm))


def apply(t: Term, substitution: dict[str, Term]) -> Term:
    # The maintained substitution is idempotent. Images need one simultaneous pass.
    if isinstance(t, Var) and t.name in substitution:
        return act(t.perm, substitution[t.name])
    if isinstance(t, Abs):
        return Abs(t.binder, apply(t.body, substitution))
    if isinstance(t, App):
        return App(t.name, tuple(apply(x, substitution) for x in t.args))
    return t


@dataclass
class Result:
    substitution: dict[str, Term]
    fresh: set[tuple[str, str]]
    trace: list[dict]
    conflict: dict | None = None


def solve(goals: list[Goal]) -> Result:
    work = deque(goals)
    bindings = {}
    # Every retained obligation keeps its source, for later reactivation on binding.
    dormant = {}
    trace = []

    def record(rule, source, goal, **details):
        trace.append(dict(rule=rule, source=source, goal=goal, **details))

    while work:
        raw = work.popleft()
        l, r = apply(raw.left, bindings), apply(raw.right, bindings)
        source = raw.source
        current = Goal(l, raw.op, r, source).statement()

        def fail(reason):
            record("conflict", source, current, reason=reason)
            return Result(bindings, set(dormant), trace, dict(reason=reason, source=source, goal=current))

        def reduce(rule, children):
            record(rule, source, current, produces=[x.statement() for x in children])
            work.extendleft(reversed(children))

        if raw.op == "#":
            a = l.name
            if isinstance(r, Var):
                preimage = dict(inverse(r.perm)).get(a, a)
                dormant.setdefault((preimage, r.name), source)
                record("fresh-suspension", source, current, residual=f"{preimage} # {r.name}")
            elif isinstance(r, Abs):
                children = [] if a == r.binder else [Goal(l, "#", r.body, source + ".body")]
                reduce("fresh-abstraction", children)
            elif isinstance(r, App):
                reduce("fresh-constructor", [Goal(l, "#", x, f"{source}.{i}") for i, x in enumerate(r.args, 1)])
            elif a == r.name:
                return fail("atom occurs free")
            else:
                reduce("fresh-atom", [])
            continue

        if isinstance(l, Var) and isinstance(r, Var) and l.name == r.name:
            p, q = dict(l.perm), dict(r.perm)
            ds = sorted(a for a in p.keys() | q.keys() if p.get(a, a) != q.get(a, a))
            reduce("disagreement", [Goal(Atom(a), "#", Var(l.name), source + ".ds") for a in ds])
        elif isinstance(l, Var) or isinstance(r, Var):
            var, rhs = (l, r) if isinstance(l, Var) else (r, l)
            if var.name in variables(rhs):
                return fail("occurs check")
            image = act(inverse(var.perm), rhs)
            binding = {var.name: image}
            bindings = {name: apply(t, binding) for name, t in bindings.items()}
            bindings.update(binding)
            wake = []
            for key, origin in list(dormant.items()):
                a, name = key
                if name == var.name:
                    wake.append(Goal(Atom(a), "#", image, origin + ".recheck"))
                    del dormant[key]
            record("bind", source, current, binding=f"{var.name} := {show(image)}",
                   recheck=[x.statement() for x in wake])
            work.extendleft(reversed(wake))
        elif isinstance(l, Abs) and isinstance(r, Abs):
            if l.binder == r.binder:
                reduce("same-binder", [Goal(l.body, "=", r.body, source + ".body")])
            else:
                reduce("rename-binder", [
                    Goal(Atom(l.binder), "#", r.body, source + ".guard"),
                    Goal(l.body, "=", act(swap(l.binder, r.binder), r.body), source + ".body"),
                ])
        elif isinstance(l, App) and isinstance(r, App) and (l.name, len(l.args)) == (r.name, len(r.args)):
            reduce("constructor", [Goal(x, "=", y, f"{source}.{i}") for i, (x, y) in enumerate(zip(l.args, r.args), 1)])
        elif isinstance(l, Atom) and l == r:
            reduce("same-atom", [])
        else:
            return fail("rigid heads differ")
    return Result(bindings, set(dormant), trace)
