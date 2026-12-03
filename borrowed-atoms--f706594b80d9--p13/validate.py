"""Reproduce the finite model experiment. Run python3 -B validate.py."""
import hashlib
import itertools
import json
from pathlib import Path
import re

from check import all_variables, answer_goals, evaluate
from syntax import Abs, App, Atom, Var, problem, show
from unify import solve


ATOMS = ["a", "b", "c", "z"]  # z is deliberately absent from the test equations
RENAME = {"a": "b", "b": "c", "c": "a"}
ROOT = Path(__file__).resolve().parent


def rename(text):
    return re.sub(r"[A-Za-z][A-Za-z0-9_]*", lambda s: RENAME.get(s[0], s[0]), text)


def universe():
    atoms = [Atom(a) for a in ATOMS]
    return atoms + [Abs(a, t) for a in ATOMS for t in atoms] + [
        App("f", (t,)) for t in atoms] + [App("nil", ())]


def systems():
    cases = {p.stem: p.read_text() for p in sorted((ROOT / "examples").glob("*.nom"))}
    cases.update({
        "shadow-free": "[a][a]a = [b][c]b",
        "chain": "X = f(Y)\n(a b)*Y = b",
        "arity": "k(a) = k(a, b)",
        "fresh-alias": "a # X\nX = (b c)(a b)*Y",
        "fresh-cycle": "a # X\nb # Y\nX = Y\nY = a",
        "ground-permutation": "(a b)(b c)*X = c",
        "suspend-binder": "[a](b c)*X = [b](a c)*Y",
        "same-orbit": "(a b)(b c)*X = (b c)(a c)*X",
        "free-binder": "[a]X = [b]a",
        "asymmetric-nesting": "[a][b]X = [b][c]Y",
        "root-fresh-bound": "a # [a]X",
        "multi-occurrence": "pair([a]X, X) = pair([b]Y, (a b)*Y)",
    })
    return cases


def experiment(label, source, values):
    goals = problem(source)
    names = sorted(all_variables(goals))
    output = solve(goals)
    equations = answer_goals(output.substitution, output.fresh)
    weak = answer_goals(output.substitution, set())
    renamed_goals = problem(rename(source))
    renamed_output = solve(renamed_goals)
    renamed_equations = answer_goals(renamed_output.substitution, renamed_output.fresh)
    renamed_values = [problem("X = " + rename(show(t)))[0].right for t in values]
    stats = dict(case=label, problem=source.strip(), assignments=0, original_models=0, answer_models=0,
                 false_positives=0, false_negatives=0, equivariance_errors=0, weakened_false_positives=0)
    digest = hashlib.sha256()
    for indices in itertools.product(range(len(values)), repeat=len(names)):
        env = {name: values[i] for name, i in zip(names, indices)}
        transported = {name: renamed_values[i] for name, i in zip(names, indices)}
        direct = all(evaluate(g, env) for g in goals)
        predicted = not output.conflict and all(evaluate(g, env) for g in equations)
        weakened = not output.conflict and all(evaluate(g, env) for g in weak)
        other = not renamed_output.conflict and all(evaluate(g, transported) for g in renamed_equations)
        stats["assignments"] += 1
        stats["original_models"] += int(direct)
        stats["answer_models"] += int(predicted)
        stats["false_positives"] += int(predicted and not direct)
        stats["false_negatives"] += int(direct and not predicted)
        stats["equivariance_errors"] += int(predicted != other)
        stats["weakened_false_positives"] += int(weakened and not direct)
        if weakened and not direct and "weak_counterexample" not in stats:
            stats["weak_counterexample"] = {v: show(t) for v, t in env.items()}
        digest.update(bytes((int(direct), int(predicted), int(other), int(weakened))))
    stats["predicate_bytes_sha256"] = digest.hexdigest()
    return stats


def main():
    values = universe()
    cases = [experiment(k, v, values) for k, v in systems().items()]
    # Every pair of these open terms is a one-equation test; no random sampling.
    terms = ["a", "b", "X", "Y", "nil()", "(a b)*X", "(b c)(a b)*Y",
             "[a]X", "[b]Y", "[a][a]X", "f(X)", "f(a)"]
    grid = [experiment(f"{i},{j}", f"{left} = {right}", values)
            for i, left in enumerate(terms) for j, right in enumerate(terms)]
    metrics = ["assignments", "original_models", "answer_models", "false_positives",
               "false_negatives", "equivariance_errors", "weakened_false_positives"]
    total = {k: sum(r[k] for r in cases + grid) for k in metrics}
    result = dict(universe=[show(t) for t in values], grid_terms=terms, cases=cases,
                  grid=grid, total=total)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(any(total[k] for k in ["false_positives", "false_negatives", "equivariance_errors"])
               or not total["weakened_false_positives"])


if __name__ == "__main__":
    raise SystemExit(main())
