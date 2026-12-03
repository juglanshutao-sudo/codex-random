"""First-order finite trees. Occurs-check follows aliases before any new binding."""
from horn import Compound, MAX_DEPTH, MAX_NODES, Var

class TermLimit(Exception):
    pass

def deref(term, env):
    while isinstance(term, Var) and term in env:
        term = env[term]
    return term

def fresh_term(term, scope):
    if isinstance(term, Var):
        return Var(term.name, scope, term.anonymous)
    if isinstance(term, Compound):
        return Compound(term.name, tuple(fresh_term(arg, scope) for arg in term.args))
    return term

def occurs(var, term, env):
    pending, visited = [term], set()
    while pending:
        node = deref(pending.pop(), env)
        if isinstance(node, Var) and node == var:
            return True
        if isinstance(node, Compound) and id(node) not in visited:
            visited.add(id(node))
            pending.extend(node.args)
    return False

def match(left_args, right_args, original):
    env = original.copy()
    pairs = list(zip(left_args, right_args, strict=True))
    pairs.reverse()
    compared = set()
    while pairs:
        left, right = pairs.pop()
        left, right = deref(left, env), deref(right, env)
        if left is right:
            continue
        if isinstance(left, Var) or isinstance(right, Var):
            var, other = (left, right) if isinstance(left, Var) else (right, left)
            if isinstance(other, Var) and other == var:
                continue
            if occurs(var, other, env):
                return None, var
            env[var] = other
        elif isinstance(left, Compound) and isinstance(right, Compound):
            if left.name != right.name or len(left.args) != len(right.args):
                return None, None
            key = (id(left), id(right))
            if key not in compared:
                compared.add(key)
                pairs.extend(reversed(list(zip(left.args, right.args, strict=True))))
        elif left != right:
            return None, None
    return env, None

def render_term(term, env, name=lambda var: var.name):
    remaining = MAX_NODES
    def render(node, depth):
        nonlocal remaining
        remaining -= 1
        if remaining < 0:
            raise TermLimit(f"展开单项超过 {MAX_NODES} 个节点")
        node = deref(node, env)
        if isinstance(node, Var):
            return name(node)
        if isinstance(node, Compound):
            if depth >= MAX_DEPTH:
                raise TermLimit(f"展开单项超过 {MAX_DEPTH} 层")
            return node.name + "(" + ",".join(render(arg, depth + 1) for arg in node.args) + ")"
        return node
    return render(term, 0)
