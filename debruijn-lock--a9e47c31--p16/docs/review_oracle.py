"""Independent named-substitution differential test. Run from any directory."""
import hashlib
import json
from pathlib import Path
import random
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SEED = 0xA9E47C31


def lam(name, body):
    return ("lambda", name, body)


def app(fn, arg):
    return ("apply", fn, arg)


def parse(text):
    """Read only the grammar of the generated terms and the printed named views."""
    tokens = re.findall(r"[A-Za-z_][A-Za-z_0-9']*|[^\s]", text)
    index = 0

    def term():
        nonlocal index
        if tokens[index] in ("λ", "\\"):
            index += 1
            names = []
            while tokens[index] != ".":
                names.append(tokens[index])
                index += 1
            index += 1
            result = term()
            for name in reversed(names):
                result = lam(name, result)
            return result
        atoms = []
        while index < len(tokens) and tokens[index] != ")":
            if tokens[index] == "(":
                index += 1
                atoms.append(term())
                assert tokens[index] == ")"
            else:
                assert re.fullmatch(r"[A-Za-z_][A-Za-z_0-9']*", tokens[index])
                atoms.append(tokens[index])
            index += 1
        result, *rest = atoms
        for item in rest:
            result = app(result, item)
        return result

    result = term()
    assert index == len(tokens)
    return result


def names(t, include_binders=False):
    if isinstance(t, str):
        return {t}
    op, a, b = t
    if op == "lambda":
        found = names(b, include_binders)
        return (found | {a}) if include_binders else (found - {a})
    return names(a, include_binders) | names(b, include_binders)


def substitute(t, name, value):
    if isinstance(t, str):
        return value if t == name else t
    op, a, b = t
    if op == "apply":
        return app(substitute(a, name, value), substitute(b, name, value))
    if a == name or name not in names(b):
        return t
    if a in names(value):
        taken = names(t, True) | names(value, True) | {name}
        fresh = "_fresh"
        while fresh in taken:
            fresh += "_"
        b = substitute(b, a, fresh)
        a = fresh
    return lam(a, substitute(b, name, value))


def as_db(t, env=()):
    if isinstance(t, str):
        return "#" + str(env.index(t)) if t in env else "$" + t
    op, a, b = t
    if op == "lambda":
        return "(λ " + as_db(b, (a,) + env) + ")"
    return "(" + as_db(a, env) + " " + as_db(b, env) + ")"


def step(t, path="root", env=()):
    """Return new tree, path and contextual subtree before/after."""
    if isinstance(t, str):
        return None
    op, a, b = t
    if op == "apply" and isinstance(a, tuple) and a[0] == "lambda":
        result = substitute(a[2], a[1], b)
        return result, path, as_db(t, env), as_db(result, env)
    if op == "lambda":
        branches = [(b, ".body", (a,) + env, lambda u: lam(a, u))]
    else:
        branches = [(a, ".fn", env, lambda u: app(u, b)),
                    (b, ".arg", env, lambda u: app(a, u))]
    for child, suffix, child_env, rebuild in branches:
        changed = step(child, path + suffix, child_env)
        if changed:
            result, *record = changed
            return (rebuild(result), *record)
    return None


def check_view(view, term):
    expected = as_db(term)
    assert view["db"] == expected, (view["db"], expected)
    assert as_db(parse(view["named"])) == expected, view


def check(source, budget):
    proc = subprocess.run([sys.executable, "-B", "cli.py", "--json", "--steps", str(budget)],
                          cwd=ROOT, text=True, input=source, capture_output=True, timeout=10)
    assert proc.returncode in (0, 3), proc.stderr
    report = json.loads(proc.stdout)
    term = parse(source)
    check_view(report["initial"], term)
    count = 0
    change = step(term)
    while count < budget and change:
        term, path, before, after = change
        row = report["trace"][count]
        assert (row["path"], row["redex_db"], row["contractum_db"]) == (path, before, after)
        check_view(row["after"], term)
        count += 1
        change = step(term)
    assert report["steps"] == len(report["trace"]) == count
    assert report["next_path"] == (change[1] if change else None)
    assert report["status"] == ("budget" if change else "normal")
    assert proc.returncode == (3 if change else 0)
    assert report["free"] == sorted(names(term))
    check_view(report["final"], term)
    return count


def random_source(rng, depth, env=()):
    pool = ("x", "y", "z", "x0", "x1", "_fresh", "u'") + env
    if depth == 0 or rng.random() < 0.20:
        return rng.choice(pool)
    name = rng.choice(pool)
    kind = rng.randrange(4)
    if kind == 0:
        return "(λ" + name + "." + random_source(rng, depth-1, env+(name,)) + ")"
    if kind == 1:
        fn = random_source(rng, depth-1, env)
    else:
        body = random_source(rng, depth-1, env+(name,))
        fn = "(λ" + name + "." + body + ")"
    return "(" + fn + " " + random_source(rng, depth-1, env) + ")"


def hashes():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
            for name in ("calculus.py", "cli.py")}


def main():
    version = hashes()
    omega = "(λs.s s) (λt.t t)"
    cases = [
        ("λx y x.x", 0), (r"\x y. x (y x)", 0), ("(λx. λy. x y) y", 1),
        ("λu v.(λf.λu.f u) (u v)", 1), ("λa.(λa.a) ((λa.a) a)", 1),
        ("(λf x. f (f x)) (λx.x) x0", 7), ("(λa.k) (" + omega + ")", 1),
        ("f ((λx.x) y) ((λy.y) z)", 1), ("f ((λx.x) y) ((λy.y) z)", 2),
        ("(λx.x) x0", 0), (omega, 2), (omega, 256), ("x0'", 256),
        ("(λa.λb.λc.a (b c)) (b c)", 1), ("(λx.λx.x) y", 1),
        ("(λz.λ_fresh.λ_fresh_.z) (_fresh _fresh_)", 1),
    ]
    rng = random.Random(SEED)
    cases += [(random_source(rng, rng.randrange(2, 6)), rng.randrange(8)) for _ in range(112)]
    reductions = 0
    for source, budget in cases:
        try:
            reductions += check(source, budget)
        except Exception as exc:
            raise AssertionError((source, budget)) from exc
    assert hashes() == version, "implementation changed during review"
    print(json.dumps(dict(seed=SEED, cases=len(cases), reductions=reductions, sha256=version)))


if __name__ == "__main__":
    main()
