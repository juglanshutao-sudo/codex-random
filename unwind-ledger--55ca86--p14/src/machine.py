"""Independent concrete small-step machine with numbered allocations and scalar values."""
from collections import Counter


def run(p, choices="", failures=None, budget=1000):
    failures = failures or {}
    slots, releases, stack, trace = {}, {}, [], []
    calls, toss = Counter(), 0
    hits = {}
    pc, via = 0, "entry"

    def finish(status, reason=None):
        selectors = []
        for key, requested in failures.items():
            name, attempt = key
            outcome = "hit" if key in hits else "budget-unobserved" if status == "step-limit" else "not-reached"
            selectors.append(dict(name=name, attempt=attempt, requested=requested,
                                  observed_attempts=calls[name], outcome=outcome, **hits.get(key, {})))
        return dict(status=status, reason=reason, trace=trace, live=dict(slots),
                    releases=dict(releases), steps=len(trace), selectors=selectors)

    def event(name, kinds):
        calls[name] += 1
        selected = failures.get((name, calls[name]))
        actual = kinds[0] if selected == "*" and kinds else selected
        if actual in kinds:
            hits[(name, calls[name])] = {"pc": pc, "line": p.lines[pc], "exception": actual}
            return actual
        return None

    def release(s):
        handle = slots.pop(s)
        releases[handle] += 1
        trace[-1]["released"] = handle

    for _ in range(budget):
        if not 0 <= pc < len(p.code):
            return finish("fault", "fall-off")
        op, *a = p.code[pc]
        step = dict(pc=pc, via=via, line=p.lines[pc], op=p.code[pc], slots=dict(slots), stack=list(stack))
        trace.append(step)
        next_pc, kind, via = pc + 1, None, "next"
        if op == "open":
            if a[0] in slots:
                return finish("fault", "overwrite")
            handle = len(releases) + 1
            slots[a[0]], releases[handle] = handle, 0
            step["allocated"] = handle
        elif op in ("close", "read", "move", "call"):
            s = a[-1] if op == "call" else a[0]
            if s not in slots:
                return finish("fault", "empty-owner")
            if op == "close":
                release(s)
            elif op == "move":
                if a[1] in slots:
                    return finish("fault", "overwrite")
                slots[a[1]] = slots.pop(s)
            elif op == "read":
                kind = event("read", ["IO"])
                if kind is None:
                    stack.append(calls["read"])
            else:
                mode, *kinds = p.externs[a[0]]
                kind = event(a[0], kinds)
                if kind is None and mode == "consume":
                    release(s)
        elif op == "throw":
            kind = a[0]
        elif op == "coin":
            stack.append(toss < len(choices) and choices[toss] == "1")
            toss += 1
        elif op == "push":
            stack.append(a[0])
        elif op == "nonzero":
            if not stack or type(stack[-1]) is not int:
                return finish("fault", "stack")
            stack.append(stack.pop() != 0)
        elif op == "drop":
            if not stack:
                return finish("fault", "stack")
            stack.pop()
        elif op == "jump":
            next_pc, via = a[0], "taken"
        elif op == "branch":
            if not stack or type(stack[-1]) is not bool:
                return finish("fault", "stack")
            if stack.pop():
                next_pc, via = a[0], "taken"
        elif op == "ret":
            if slots:
                return finish("fault", "return-leak")
            if stack:
                return finish("fault", "return-stack")
            return finish("returned")
        if kind is not None:
            step["raised"] = kind
            # Select the most deeply nested matching interval in original table order.
            matches = [g for g in p.catches if g[0] <= pc < g[1] and g[2] == kind]
            if not matches:
                if slots:
                    return finish("fault", "exception-leak")
                return finish("escaped" if kind in p.throws else "fault", kind)
            next_pc = min(matches, key=lambda g: g[1] - g[0])[3]
            stack = [kind]
            step["handler"] = next_pc
            via = "catch:" + kind
        if 0 <= next_pc < len(p.code):
            dest = p.scopes[next_pc]
            source = p.scopes[pc] + ((a[0],) if op == "scope" else ())
            if dest != source[:len(dest)]:
                return finish("fault", "scope-entry")
            if any(p.slots[s] != dest[:len(p.slots[s])] for s in slots):
                return finish("fault", "scope-leak")
        else:
            return finish("fault", "fall-off")
        pc = next_pc
    return finish("step-limit", "execution budget exhausted")
