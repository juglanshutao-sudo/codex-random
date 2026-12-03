"""Reachability worklist. Stack types and exclusive occupied slots must agree at joins."""
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Frame:
    stack: tuple = ()
    owned: frozenset = frozenset()

    def json(self):
        return {"stack": self.stack, "owned": sorted(self.owned)}


class Rejected(Exception):
    def __init__(self, diagnostic):
        self.diagnostic = diagnostic


def verify(p):
    initial = Frame()
    frames = {0: initial}
    parent = {0: None}
    queue = deque([0])
    edges = []

    def path(pc):
        chain = []
        while parent[pc] is not None:
            prev, edge = parent[pc]
            chain.append({"pc": pc, "line": p.lines[pc], "via": edge})
            pc = prev
        return [{"pc": pc, "line": p.lines[pc], "via": "entry"}, *reversed(chain)]

    def fail(code, detail, **extra):
        raise Rejected(dict(code=code, detail=detail, pc=pc, line=p.lines[pc],
                            instruction=p.code[pc], incoming=frames[pc].json(), path=path(pc), **extra))

    def transfer(t, edge, st, own):
        new = Frame(tuple(st), frozenset(own))
        if not 0 <= t < len(p.code):
            fail("fall-off", "execution reaches the end without ret or throw", edge=edge)
        src_scope, dest_scope = p.scopes[pc], p.scopes[t]
        if edge == "next" and op == "scope":
            src_scope += (args[0],)
        if src_scope[:len(dest_scope)] != dest_scope:
            fail("scope-entry", f"{edge} jumps into scope {dest_scope}", target=t, edge=edge)
        escaping = [s for s in sorted(own) if not p.visible(s, t)]
        if escaping:
            fail("scope-leak", f"{edge} leaves owners {escaping} behind", target=t, edge=edge)
        edges.append([pc, edge, t])
        if t not in frames:
            frames[t], parent[t] = new, (pc, edge)
            queue.append(t)
        elif frames[t] != new:
            fail("join", f"incompatible frames at pc {t}", target=t, first=frames[t].json(),
                 first_path=path(t), second=new.json(),
                 second_path=path(pc) + [{"pc": t, "line": p.lines[t], "via": edge}])

    def exception(kind):
        t = p.handler(pc, kind)
        if t is None:
            if own:
                fail("exception-leak", f"uncaught {kind} exits with {sorted(own)}", exception=kind)
            if kind not in p.throws:
                fail("effect", f"undeclared exception {kind}", exception=kind)
            edges.append([pc, "escape:" + kind, None])
        else:
            transfer(t, "catch:" + kind, ("error",), own)

    def pop(expected=None):
        if not st or expected and st[-1] != expected:
            fail("stack", f"expected {expected or 'one value'}, got {st}")
        st.pop()

    def live(s):
        if s not in own:
            fail("empty-owner", f"{s} is empty or moved")

    def empty(s):
        if s in own:
            fail("overwrite", f"{s} already owns a handle")

    try:
        while queue:
            pc = queue.popleft()
            frame = frames[pc]
            st, own = list(frame.stack), set(frame.owned)
            op, *args = p.code[pc]
            if op == "open":
                empty(args[0])
                own.add(args[0])
            elif op in ("close", "read", "move", "call"):
                owner = args[-1] if op == "call" else args[0]
                live(owner)
                if op == "read":
                    exception("IO")
                    st.append("int")
                elif op == "move":
                    empty(args[1])
                    own.remove(owner)
                    own.add(args[1])
                elif op == "close":
                    own.remove(owner)
                else:
                    mode, *kinds = p.externs[args[0]]
                    for kind in kinds:
                        exception(kind)
                    if mode == "consume":
                        own.remove(owner)
            elif op == "push":
                st.append("int")
            elif op == "coin":
                st.append("bool")
            elif op == "nonzero":
                pop("int")
                st.append("bool")
            elif op == "drop":
                pop()
            elif op in ("jump", "branch"):
                if op == "branch":
                    pop("bool")
                transfer(args[0], "taken", st, own)
                if op == "jump":
                    continue
            elif op == "ret":
                if own:
                    fail("return-leak", f"return leaves {sorted(own)}")
                if st:
                    fail("return-stack", f"void return leaves {st}")
                continue
            elif op == "throw":
                exception(args[0])
                continue
            transfer(pc + 1, "next", st, own)
    except Rejected as r:
        return {"accepted": False, "diagnostic": r.diagnostic}
    return {"accepted": True, "frames": {pc: f.json() for pc, f in sorted(frames.items())},
            "edges": edges, "unreachable": sorted(set(range(len(p.code))) - frames.keys())}
