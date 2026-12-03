"""Check branch identity, implicit contexts, real TaskGroup handling and baseline drift."""
import asyncio
from collections import Counter
from itertools import product
import json
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bough import analyze
from native import encode, trace
from verify import group, leaf, rule


def check_baseline():
    run = subprocess.run([sys.executable, "-B", str(ROOT / "checks/verify.py")],
                         check=True, capture_output=True, text=True)
    current = json.loads(run.stdout)
    frozen = json.loads((ROOT / "evidence/v1-comparison.json").read_text())
    for field in ("targeted", "generated", "totals", "supported_leaf_checks", "named_evidence", "per_case"):
        assert current[field] == frozen[field], field
    errors = current["cli_failures_expected"].copy()
    previous = frozen["cli_failures_expected"].copy()
    assert "raise_matched" in errors.pop("unknown_action") and "raise_matched" not in previous.pop("unknown_action")
    assert errors == previous
    return current["totals"]


async def worker(exc):
    raise exc


async def fail_tasks(items):
    async with asyncio.TaskGroup() as tasks:
        for item in items:
            tasks.create_task(worker(item))


def taskgroup_case():
    failures = [ValueError("same"), KeyError("same"), ValueError("same"), TypeError("same"), OSError("same")]
    ids = dict(zip(failures, ["a", "b", "c", "d", "e"], strict=True))
    new = RuntimeError("invalid batch")
    ids[new] = "replacement"
    try:
        try:
            try:
                asyncio.run(fail_tasks(failures))
            except ExceptionGroup as group_error:
                tree = encode(group_error, ids)
                raise
        except* ValueError:
            raise new
        except* LookupError as matched:
            raise matched
        except* OSError:
            raise
    except ExceptionGroup as final:
        end = encode(final, ids)
        actual_context = encode(new.__context__, ids)
        assert final.exceptions[0] is new
    rules = [rule(0, ["ValueError"], "raise_new"), rule(1, ["LookupError"], "raise_matched"),
             rule(2, ["OSError"], "reraise")]
    rules[0]["exception"] = leaf("replacement", "RuntimeError", "invalid batch")
    doc = {"tree": tree, "handlers": rules}
    model = analyze(doc, explain=True)
    assert model["final"] == end and model["propagation"][0]["context"] == actual_context
    assert model["propagation"][0]["source_ids"] == ["a", "c"]
    assert model == trace(doc, explain=True)
    return {"input_from_taskgroup": doc, "actual_final": end, "actual_new_context": actual_context,
            "model_routes": model["propagation"]}


def comparison_matrix():
    a, b, c = leaf("a", "ValueError"), leaf("b", "KeyError"), leaf("c", "ValueError")
    shapes = [group("", a, b, c), group("", group("", b, a), group("", c))]
    patterns = [["ValueError"], ["LookupError"], ["RuntimeError"], ["Exception"]]
    options = list(product(patterns, ["swallow", "reraise", "raise_matched", "raise_new"]))
    counts = Counter()
    for shape in shapes:
        for selected in product(options, repeat=2):
            rules = [rule(i, *choice) for i, choice in enumerate(selected)]
            doc = {"tree": shape, "handlers": rules}
            actual = analyze(doc, explain=True)
            oracle = trace(doc, explain=True)
            assert actual == oracle, (doc, actual, oracle)
            counts["cases"] += 1
            counts["steps"] += len(rules)
            counts["branch_paths"] += len(oracle["propagation"])
            for item in oracle["propagation"]:
                counts[item["kind"]] += 1
                if item["context"] and len(item["source_ids"]) > 1:
                    counts["contexts_with_multiple_sources"] += 1
    return dict(counts)


def main():
    sample = ROOT / "examples/branch-origins.json"
    doc = json.loads(sample.read_text())
    demo = json.loads((ROOT / "examples/branch-origins.trace.json").read_text())
    cli = subprocess.run([sys.executable, "-B", str(ROOT / "bough.py"), "--explain", str(sample)],
                         check=True, capture_output=True, text=True)
    expected = trace(doc, explain=True)
    assert json.loads(cli.stdout) == expected == demo
    # Change only the explicit raise into a bare raise. Both carry b, but at different paths.
    bare = json.loads(sample.read_text())
    bare["handlers"][1]["action"] = "reraise"
    bare_view = analyze(bare, explain=True)
    assert bare_view == trace(bare, explain=True)
    assert len(expected["propagation"]) == 3 and len(bare_view["propagation"]) == 2
    old = expected["propagation"][-1]
    assert old["source_ids"] == ["d", "e"] and bare_view["propagation"][-1]["source_ids"] == ["b", "d", "e"]
    report = {"runtime": f"{platform.python_implementation()} {platform.python_version()}",
              "baseline": check_baseline(), "expanded_matrix": comparison_matrix(),
              "explicit_demo_routes": expected["propagation"], "bare_variant_routes": bare_view["propagation"],
              "native_taskgroup": taskgroup_case()}
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
