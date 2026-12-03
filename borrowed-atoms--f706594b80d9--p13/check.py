"""Independent semantic evaluator. Uses binder indices, no unifier operations."""
from syntax import Abs, App, Atom, Goal, Term, Var, variables


def normal(t: Term, env: dict[str, Term], fresh=frozenset(), scope=(), actions=()):
    """Represent bound atoms by indices and free atoms by their original names."""
    def rename(a):
        for p in actions:
            a = p.get(a, a)
        return a

    def atom_key(a):
        return ("bound", scope.index(a)) if a in scope else ("free", a)

    if isinstance(t, Atom):
        return atom_key(rename(t.name))
    if isinstance(t, Abs):
        return ("abs", normal(t.body, env, fresh, (rename(t.binder),) + scope, actions))
    if isinstance(t, App):
        return ("app", t.name, tuple(normal(x, env, fresh, scope, actions) for x in t.args))
    permutations = (dict(t.perm),) + actions
    if t.name in env:
        # Substitution is simultaneous. Returned images have no solved variables.
        return normal(env[t.name], {}, fresh, scope, permutations)

    # At a suspended unknown, tabulate how each possible free input atom would
    # appear at this occurrence. Outside this finite set the action is identity.
    candidates = set(scope).union(*(p.keys() for p in permutations))
    exceptions = []
    for a in sorted(candidates):
        if (a, t.name) in fresh:
            continue
        image = a
        for p in permutations:
            image = p.get(image, image)
        observation = atom_key(image)
        if observation != ("free", a):
            exceptions.append((a, observation))
    return ("var", t.name, tuple(exceptions))


def possibly_free(key, atom, fresh):
    tag = key[0]
    if tag == "free":
        return key[1] == atom
    if tag == "bound":
        return False
    if tag == "abs":
        return possibly_free(key[1], atom, fresh)
    if tag == "app":
        return any(possibly_free(x, atom, fresh) for x in key[2])
    _, var, entries = key
    table = dict(entries)
    candidates = table.keys() | {atom}
    return any((a, var) not in fresh and table.get(a, ("free", a)) == ("free", atom)
               for a in candidates)


def evaluate(g: Goal, env, fresh=frozenset()):
    right = normal(g.right, env, fresh)
    if g.op == "#":
        return not possibly_free(right, g.left.name, fresh)
    return normal(g.left, env, fresh) == right


def all_variables(goals):
    return set().union(*(variables(g.left) | variables(g.right) for g in goals))


def failed_goals(goals, env, fresh=frozenset()):
    return [dict(source=g.source, goal=g.statement()) for g in goals if not evaluate(g, env, fresh)]


def answer_goals(bindings, fresh):
    return ([Goal(Var(v), "=", t, f"binding {v}") for v, t in sorted(bindings.items())] +
            [Goal(Atom(a), "#", Var(v), f"residual {v}") for a, v in sorted(fresh)])
