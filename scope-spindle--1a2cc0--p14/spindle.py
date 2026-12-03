"""Expand into lexical identities, retain provenance, then run the core."""
from dataclasses import dataclass, replace, field
from reader import INT, OPS, Problem, read


@dataclass(frozen=True)
class Scope:
    variables: dict = field(default_factory=dict)
    macros: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Context:
    scope: Scope = field(default_factory=Scope)
    slots: dict = field(default_factory=dict)
    origin: str = "source"


@dataclass(frozen=True)
class Actual:
    syntax: object
    context: Context
    formal_at: str
    call: str


@dataclass(frozen=True)
class Macro:
    key: str
    params: tuple
    template: object
    scope: Scope


class Expander:
    def __init__(self, mode, budget):
        self.mode = mode
        self.budget = budget
        self.steps = 0
        self.bindings = {}
        self.definitions = {}
        self.calls = []
        self.references = []
        self.transfers = {}
        self.location = {}

    def expand(self, form, ctx, calls=(), via=(), depth=0, route=()):
        self.steps += 1
        self.location = {"calls": list(calls), "via": list(via), "route": list(route)}
        if self.steps > self.budget:
            raise Problem("budget", form.at, f"expansion exceeded {self.budget} visits")
        if depth > 160:
            raise Problem("depth", form.at, "expanded expression depth exceeds 160")

        def descend(expr, context=ctx):
            return self.expand(expr, context, calls, via, depth + 1, route)

        atom = form.atom
        if atom is not None:
            if INT.fullmatch(atom):
                return {"type": "int", "value": int(atom), "at": form.at}
            if atom in ctx.slots:
                actual = ctx.slots[atom]
                saved = actual.context
                if self.mode == "naive":
                    saved = replace(saved, scope=ctx.scope)
                transfer = f"t{len(self.transfers)+1}"
                self.transfers[transfer] = dict(
                    id=transfer, call=actual.call, parameter=atom, formal_at=actual.formal_at,
                    use_at=form.at, actual_at=actual.syntax.at, actual_origin=actual.context.origin,
                    calls=list(calls), via=list(via), route=list(route))
                return self.expand(actual.syntax, saved, calls, via + (f"{actual.call}.{atom}",),
                                   depth + 1, route + (transfer,))
            target = ctx.scope.variables.get(atom)
            if target is None:
                self.location["name"] = atom
                raise Problem("unbound", form.at, f"unbound variable '{atom}'")
            self.references.append(dict(name=atom, at=form.at, binding=target, origin=ctx.origin,
                                        calls=list(calls), via=list(via), route=list(route)))
            return {"type": "ref", "binding": target, "at": form.at}
        head, *args = form.parts
        op = head.atom
        if op in OPS:
            return dict(type=op, args=[descend(arg) for arg in args], at=head.at,
                        calls=list(calls), via=list(via), route=list(route))
        if op == "let":
            entries = []
            variables = ctx.scope.variables.copy()
            for pair in args[0].parts:
                binder, rhs = pair.parts
                value = descend(rhs)  # All initializers see the outer scope.
                key = f"v{len(self.bindings)+1}"
                variables[binder.atom] = key
                self.bindings[key] = dict(name=binder.atom, at=binder.at, origin=ctx.origin,
                                          calls=list(calls), via=list(via), route=list(route))
                entries.append({"binding": key, "init": value})
            body_ctx = replace(ctx, scope=replace(ctx.scope, variables=variables))
            return dict(type="let", bindings=entries, body=descend(args[1], body_ctx), at=head.at)
        if op == "macro":
            keyword, *params = args[0].parts
            key = f"m{len(self.definitions)+1}"
            self.definitions[key] = dict(name=keyword.atom, at=keyword.at, parameters=[p.atom for p in params],
                                         parameter_sites={p.atom: p.at for p in params}, origin=ctx.origin,
                                         calls=list(calls), via=list(via), route=list(route))
            macro = Macro(key, tuple(p.atom for p in params), args[1], ctx.scope)
            scope = replace(ctx.scope, macros=ctx.scope.macros | {keyword.atom: macro})
            return descend(args[2], replace(ctx, scope=scope))
        macro = ctx.scope.macros.get(op)
        if macro is None:
            self.location["name"] = op
            raise Problem("unbound-macro", head.at, f"unknown macro '{op}'")
        if len(args) != len(macro.params):
            self.location["name"] = op
            raise Problem("arity", head.at, f"'{op}' expects {len(macro.params)} arguments, received {len(args)}")
        call = f"e{len(self.calls)+1}"
        self.calls.append(dict(id=call, macro=macro.key, name=op, at=head.at, origin=ctx.origin,
                               parent=calls[-1] if calls else None, via=list(via), route=list(route)))
        sites = self.definitions[macro.key]["parameter_sites"]
        slots = {p: Actual(a, ctx, sites[p], call) for p, a in zip(macro.params, args)}
        base = macro.scope if self.mode == "hygienic" else ctx.scope
        return self.expand(macro.template, Context(base, slots, call), calls + (call,), via, depth + 1, route)


def evaluate(node, store):
    kind = node["type"]
    if kind == "int":
        return node["value"]
    if kind == "ref":
        return store[node["binding"]]
    if kind == "let":
        local = {entry["binding"]: evaluate(entry["init"], store) for entry in node["bindings"]}
        return evaluate(node["body"], store | local)
    left, right = [evaluate(child, store) for child in node["args"]]
    if kind == "+":
        value = left + right
    elif kind == "-":
        value = left - right
    else:
        value = left * right
    if value.bit_length() > 512:
        problem = Problem("integer-limit", node["at"], "calculation exceeded 512 bits")
        problem.detail.update({k: node[k] for k in ("calls", "via", "route")})
        raise problem
    return value


def run(source, mode="hygienic", budget=4096):
    if mode not in {"hygienic", "naive"} or not (1 <= budget <= 20000):
        raise ValueError("invalid mode or budget")
    exp = Expander(mode, budget)
    result = dict(mode=mode, definitions=exp.definitions, calls=exp.calls, bindings=exp.bindings,
                  references=exp.references, transfers=exp.transfers)
    try:
        root = read(source)
        result["core"] = exp.expand(root, Context())
        result["value"] = evaluate(result["core"], {})
    except Problem as err:
        result["error"] = err.detail
        if "core" not in result:
            result["error"].update(exp.location)
    result["visits"] = exp.steps
    return result
