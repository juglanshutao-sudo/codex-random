"""Exact trace differential, deliberately lossy baseline and CLI validation tests."""
import argparse
import builtins
from hashlib import sha256
from collections import Counter
from copy import deepcopy
from itertools import product
import json
import platform
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from bough import analyze
from native import trace, walk


def leaf(key, cls, message="same"):
    return {"id": key, "type": cls, "message": message}


def rule(i, kinds, action):
    result = {"id": f"h{i}", "types": kinds, "action": action}
    if action == "raise_new":
        result["exception"] = leaf(f"n{i}", "RuntimeError")
    return result


def group(label, *children):
    return {"group": label, "children": list(children)}


def flat_baseline(doc):
    """Flatten, dispatch from a queue including replacements, and emit uncaught leaves."""
    waiting = [item for item, _ in walk(doc["tree"])]
    forwarded = []
    for handler in doc["handlers"]:
        kinds = tuple(getattr(builtins, t) for t in handler["types"])
        hit = [x for x in waiting if issubclass(getattr(builtins, x["type"]), kinds)]
        waiting = [x for x in waiting if x not in hit]
        if handler["action"] == "reraise":
            forwarded.extend(hit)
        if handler["action"] == "raise_new" and hit:
            waiting.append(handler["exception"])
    forwarded.extend(waiting)
    if not forwarded:
        return None
    if len(forwarded) == 1:
        return forwarded[0]
    return group("", *forwarded)


def targeted():
    a, b, c = leaf("a", "ValueError"), leaf("b", "KeyError"), leaf("c", "ValueError")
    d = leaf("d", "TypeError")
    root = group("root", a, group("same-label", b, group("same-label", c, d)))
    both = [rule(0, ["LookupError"], "reraise"), rule(1, ["ValueError"], "reraise"),
            rule(2, ["TypeError"], "swallow")]
    return {
        "three_levels_duplicate_messages": json.loads((HERE / "examples/batch.json").read_text()),
        "two_reraises_interleaved": {"tree": root, "handlers": both},
        "single_new_bare": {"tree": group("", a), "handlers": [rule(0, ["Exception"], "raise_new")]},
        "single_original_keeps_group": {"tree": group("root", group("", a)), "handlers": []},
        "new_bypasses_sibling": {"tree": group("one", a), "handlers": [
            rule(0, ["ValueError"], "raise_new"), rule(1, ["RuntimeError"], "swallow")]},
        "two_fresh_one_old": {"tree": root, "handlers": [
            rule(0, ["LookupError"], "raise_new"), rule(1, ["TypeError"], "raise_new")]},
        "base_first_shadows_later": {"tree": root, "handlers": [
            rule(0, ["BaseException"], "swallow"), rule(1, ["ValueError"], "reraise")]},
        "tuple_matches_subclasses": {"tree": root, "handlers": [
            rule(0, ["LookupError", "TypeError"], "swallow")]},
        "alias_free_hierarchy": {"tree": group("io", leaf("x", "BrokenPipeError"),
            leaf("y", "FileNotFoundError")), "handlers": [
            rule(0, ["ConnectionError"], "raise_new"), rule(1, ["OSError"], "reraise")]},
        "fresh_order_no_old": {"tree": group("root", b, a), "handlers": [
            rule(0, ["ValueError"], "raise_new"), rule(1, ["KeyError"], "raise_new")]},
    }


def generated():
    a, b, c = leaf("a", "KeyError"), leaf("b", "ValueError"), leaf("c", "TypeError")
    roots = [group("lane", a, b, c), group("lane", group("lane", c, a), b),
             group("", b, group("", group("q", a), c))]
    selectors = [["LookupError"], ["ValueError"], ["RuntimeError"], ["Exception"]]
    actions = ["swallow", "reraise", "raise_new"]
    for shape, tree in enumerate(roots):
        options = list(product(selectors, actions))
        for i, (left, right) in enumerate(product(options, repeat=2)):
            yield f"shape{shape}/pair{i}", {"tree": tree,
                  "handlers": [rule(0, *left), rule(1, *right)]}


def cli(input_text, *args):
    return subprocess.run([sys.executable, str(HERE / "bough.py"), *args],
                          input=input_text, text=True, capture_output=True)


def cli_checks(doc):
    def changed(mutator):
        data = deepcopy(doc)
        mutator(data)
        return json.dumps(data)
    cases = {
        "malformed": "{",
        "duplicate_member": '{"tree":0,"tree":1,"handlers":[]}',
        "empty_group": changed(lambda d: d["tree"].update(children=[])),
        "duplicate_leaf": changed(lambda d: d["tree"]["children"][0].update(id="b")),
        "duplicate_new": changed(lambda d: d["handlers"][1]["exception"].update(id="a")),
        "duplicate_handler": changed(lambda d: d["handlers"][1].update(id="value")),
        "no_root_group": changed(lambda d: d.update(tree=leaf("a", "ValueError"))),
        "group_match": changed(lambda d: d["handlers"][0].update(types=["ExceptionGroup"])),
        "unknown_type": changed(lambda d: d["handlers"][0].update(types=["MyError"])),
        "unknown_action": changed(lambda d: d["handlers"][0].update(action="raise e")),
        "empty_selector": changed(lambda d: d["handlers"][0].update(types=[])),
        "extra_fields": changed(lambda d: d["tree"].update(typo=1)),
    }
    errors = {}
    for key, text in cases.items():
        run = cli(text)
        assert run.returncode == 2 and not run.stdout and run.stderr.startswith("bough: "), key
        errors[key] = run.stderr.strip()
    good = cli(json.dumps(doc))
    assert good.returncode == 0 and json.loads(good.stdout) == trace(doc)
    file_run = cli("", str(HERE / "examples/batch.json"))
    assert file_run.returncode == 0 and file_run.stdout == good.stdout
    assert json.loads(good.stdout) == json.loads((HERE / "examples/batch.trace.json").read_text())
    kinds = json.loads(cli("", "--types").stdout)
    for t in kinds["leaves"]:
        case = {"tree": group("k", leaf("z", t)), "handlers": [rule(0, [t], "reraise")]}
        assert analyze(case) == trace(case), t
    return errors, len(kinds["leaves"])


def digest(obj):
    data = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    return sha256(data).hexdigest()


def main():
    named = targeted()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=sorted(named), help="replay one named counterexample")
    args = parser.parse_args()
    if args.case:
        case = named[args.case]
        native = trace(case)
        model = analyze(case)
        baseline = flat_baseline(case)
        assert model == native
        print(json.dumps({"input": case, "model": model, "native": native,
                          "flat_baseline_final": baseline,
                          "flat_baseline_matches_final": baseline == native["final"]}, indent=2))
        return
    totals = Counter()
    detail = {}
    rows = []
    for key, case in [*named.items(), *generated()]:
        oracle = trace(case)
        actual = analyze(case)
        baseline = flat_baseline(case)
        assert oracle == actual, (key, case, actual, oracle)
        totals["cases"] += 1
        totals["handler_steps"] += len(oracle["steps"])
        totals["model_exact_trace"] += 1
        totals["model_exact_final"] += int(actual["final"] == oracle["final"])
        totals["baseline_exact_final"] += int(baseline == oracle["final"])
        rows.append({"case": key, "native_trace_sha256": digest(oracle),
                     "model_trace_sha256": digest(actual), "native_final_sha256": digest(oracle["final"]),
                     "baseline_final_sha256": digest(baseline)})
        if key in named:
            detail[key] = {"input": case, "native_trace": oracle, "flat_baseline_final": baseline}
    errors, type_count = cli_checks(named["three_levels_duplicate_messages"])
    result = {"runtime": f"{platform.python_implementation()} {platform.python_version()}",
              "targeted": len(named), "generated": totals["cases"] - len(named),
              "totals": dict(totals), "supported_leaf_checks": type_count,
              "cli_failures_expected": errors, "named_evidence": detail, "per_case": rows}
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
