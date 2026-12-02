"""Run from any directory with python -B checks/check.py. No network or packages."""
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import named_oracle as ref
from binder import record
from calculus import MAX_DEPTH, frames, free_names, parse, render


@lru_cache(None)
def all_trees(size):
    if size == 1:
        return [ref.variable(x) for x in ("x", "y")]
    result = [ref.abstraction(x, t) for x in ("x", "y") for t in all_trees(size - 1)]
    for left in range(1, size - 1):
        for fn in all_trees(left):
            for arg in all_trees(size - left - 1):
                result.append(ref.application(fn, arg))
    return result


def random_tree(size, rng):
    vocab = ["x", "y", "v0", "v1", "q'"]
    if size == 1:
        return ref.variable(rng.choice(vocab))
    if size == 2 or rng.random() < 0.35:
        return ref.abstraction(rng.choice(vocab), random_tree(size - 1, rng))
    left = rng.randint(1, size - 2)
    return ref.application(random_tree(left, rng), random_tree(size - left - 1, rng))


def apart(t, scope=None, depth=0):
    scope = scope or {}
    if t[0] == "v":
        return ref.variable(scope.get(t[1], t[1]))
    if t[0] == "a":
        return ref.application(apart(t[1], scope, depth), apart(t[2], scope, depth))
    new = "fresh" + str(depth)
    return ref.abstraction(new, apart(t[2], {**scope, t[1]: new}, depth + 1))


def differential(start, budget, counts):
    src = ref.source(start)
    assert render(parse(src)) == render(parse(ref.source(apart(start)))), src
    for strategy in ("outer", "inner"):
        current = start
        counts["runs"] += 1
        for step, (actual, path, action) in enumerate(frames(src, strategy, budget)):
            counts["frames"] += 1
            rebuilt = render(actual)
            assert parse(rebuilt) == actual and ref.equivalent(ref.read(rebuilt), current), (src, strategy, step, rebuilt)
            assert free_names(actual) == ref.names(current, free=True), (src, step)
            chosen = ref.select(current, strategy)
            expected = "normal_form" if chosen is None else ("step_limit" if step == budget else "reduce")
            assert (path, action) == (chosen, expected), (src, strategy, step, path, chosen, action)
            counts[action] += 1
            if action == "reduce":
                current = ref.rewrite(current, chosen)
            else:
                break
        else:
            raise AssertionError("missing terminal frame")


def cli(*args, code=0):
    result = subprocess.run([sys.executable, "-B", str(ROOT / "binder.py"), *args],
                            capture_output=True, text=True, check=False)
    assert result.returncode == code, (args, result.stdout, result.stderr)
    return result


def boundaries():
    get = lambda s, st, n: record(s, st, n)
    omega = "(λx.x x) (λx.x x)"
    ignored = f"(λx.z) ({omega})"
    for strategy in ("outer", "inner"):
        assert get(omega, strategy, 4)["status"] == "step_limit"
        assert get("λa.(λb.b) a", strategy, 1)["frames"][0]["selected"] == "root.B"
        assert get("(λx.x) a", strategy, 1)["status"] == "normal_form"
        assert get("a", strategy, 0)["status"] == "normal_form"
        assert get("(λx.x) a", strategy, 0)["status"] == "step_limit"
    assert get(ignored, "outer", 1)["frames"][-1]["term"] == "z"
    assert get(ignored, "inner", 3)["frames"][-1]["selected"] == "root.R"
    assert get("(λx.λv0.x) v0", "outer", 1)["frames"][-1]["term"] == "λv1.v0"
    assert parse("λx.λx.x") != parse("λx.λy.x")
    assert parse("λx.λy.x") == parse("\\a b.a")
    ref_result = ref.rewrite(ref.read("(λx.λy.x) y"), "")
    assert not ref.equivalent(ref_result, ref.read("λy.y"))  # naive capture counterexample
    assert ref.names(ref_result, free=True) == {"y"}

    def balanced(n):
        if n == 1:
            return "x"
        return "(" + balanced(n // 2) + " " + balanced(n - n // 2) + ")"

    expanded = get("(λx.x x) " + balanced(513), "outer", 1)
    assert expanded["status"] == "term_limit" and len(expanded["frames"]) == 1
    assert parse(render(parse("λx." * (MAX_DEPTH - 1) + "x")))
    for bad in ("", "λx.", "1", "x !", "()", "(x", "λ x x", "x"*65, "("*221+"x"+")"*221):
        assert cli("trace", bad, code=2).stderr.startswith("binder:")
    assert "column 4" in cli("trace", "λx.", code=2).stderr
    assert "alpha_equivalent" in cli("alpha", "λx.λy.x", "λp.λq.p").stdout
    assert "alpha_different" in cli("alpha", "λx.y", "λx.x", code=1).stdout
    cli("trace", "a", "--steps", "-1", code=2)
    with TemporaryDirectory() as tmp:
        saved = Path(tmp, "witness.json")
        src = ROOT / "examples" / "capture.lambda"
        original = src.read_bytes()
        result = cli("trace", "--file", str(src), "--steps", "1", "--json").stdout
        saved.write_text(result, encoding="utf-8")
        assert "[1] λv0.y" in cli("replay", str(saved), "--step", "1").stdout
        cli("replay", str(saved), "--step", "2", code=2)
        edited = json.loads(result)
        edited["frames"][-1]["term"] = "λv0.v0"
        saved.write_text(json.dumps(edited), encoding="utf-8")
        assert "differs from recomputation" in cli("replay", str(saved), code=2).stderr
        assert src.read_bytes() == original
    print("boundary/CLI checks passed (capture, shadowing, exact/zero fuel, growth guard, replay and rejection)")


def main():
    boundaries()
    counts = Counter()
    for size in range(1, 9):
        terms = all_trees(size)
        for t in terms:
            differential(t, 4, counts)
        print(f"exhaustive named trees of size {size}: {len(terms)}")
    rng = random.Random(130060)
    for _ in range(360):
        differential(random_tree(rng.randint(9, 35), rng), 6, counts)
    print("additional generated terms: 360 (seed 130060, 9–35 nodes)")
    for path in sorted((ROOT / "examples").glob("*.lambda")):
        differential(ref.read(path.read_text()), 5, counts)
    print("editable fixtures:", len(list((ROOT / "examples").glob("*.lambda"))))
    print("differential counts:", json.dumps(dict(sorted(counts.items()))))
    print("all checks passed")


if __name__ == "__main__":
    main()
