"""Verify all examples, conflict proofs, and a generated family against actual Python classes."""
import json
import random
import subprocess
import sys
from pathlib import Path

from atelier import declarations, describe, read

ROOT = Path(__file__).resolve().parent


def cli(command, code):
    run = subprocess.run([sys.executable, "atelier.py", *command], cwd=ROOT, text=True, capture_output=True)
    assert run.returncode == code, (command, run.returncode, run.stderr)
    return json.loads(run.stdout) if run.stdout else run.stderr


def python_method(registry, owner_name, method_name, mode):
    def record(self, log):
        log.append(owner_name)
        if mode == "super":
            return getattr(super(registry[owner_name], self), method_name)(log)
        return None
    return record


def assert_certificate(reason):
    assert reason["kind"] == "precedence_conflict"
    cycle = reason["cycle"]
    assert len(cycle) >= 2
    for i, edge in enumerate(cycle):
        assert edge["after"] == cycle[(i+1) % len(cycle)]["before"]
        for source in edge["sources"]:
            seq = reason["remaining"][source]
            pos = seq.index(edge["before"])
            assert seq[pos+1] == edge["after"]


def python_oracle():
    counts = {"graphs": 0, "valid_classes": 0, "invalid_classes": 0, "actual_calls": 0}
    for seed in range(128):
        rng = random.Random(seed)
        declared = {}
        native = {"object": object}
        for i in range(9):
            name = f"C{i}"
            names = list(native)
            bases = rng.sample(names, rng.randrange(min(3, len(names))+1))
            methods = {m: rng.choice(["return", "super"]) for m in ("render", "label") if rng.random() < .56}
            declared[name] = {"bases": bases, "methods": methods}
            if all(native[b] is not None for b in bases):
                attrs = {m: python_method(native, name, m, mode) for m, mode in methods.items()}
                try:
                    native[name] = type(name, tuple(native[b] for b in bases), attrs)
                except TypeError:
                    native[name] = None
            else:
                native[name] = None
        graph = declarations({"classes": declared})
        counts["graphs"] += 1
        for name in declared:
            report = describe(graph, name, ["render", "label", "unknown"])
            cls = native[name]
            if cls is None:
                counts["invalid_classes"] += 1
                assert report["status"] == "invalid", (seed, name, report)
                assert_certificate(report["error"])
                continue
            counts["valid_classes"] += 1
            assert report["mro"] == [c.__name__ for c in cls.__mro__], (seed, name)
            for method, simulated in report["dispatch"].items():
                trace = []
                try:
                    getattr(cls(), method)(trace)
                    end = "return"
                except AttributeError:
                    end = "missing_super_target" if trace else "missing_method"
                assert (simulated["calls"], simulated["end"]) == (trace, end), (seed, name, method)
                assert simulated["owner"] == next((c.__name__ for c in cls.__mro__ if method in vars(c)), None)
                counts["actual_calls"] += 1
    return counts


def verify_examples():
    for args, code, path in [
        (["inspect", "examples/before.json", "Report", "--method", "render", "--steps"], 0, "before-trace"),
        (["inspect", "examples/conflict.json", "PrintAndArchive"], 1, "conflict"),
        (["diff", "examples/before.json", "examples/after.json", "Report", "--fail-on-change"], 1, "upgrade")
    ]:
        report = cli(args, code)
        assert report == json.loads((ROOT / "evidence" / "v1" / (path+".json")).read_text())
    repeated = cli(["diff", "examples/before.json", "examples/after.json", "Report", "--method",
                    "render", "--method", "footer", "--method", "render", "--fail-on-change"], 1)
    assert [item["method"] for item in repeated["dispatch_changes"]] == ["render"]
    ordered = cli(["inspect", "examples/before.json", "Report", "--method", "footer", "--method",
                   "render", "--method", "footer"], 0)
    assert list(ordered["dispatch"]) == ["footer", "render"]
    old = read(ROOT / "examples/before.json")
    new = read(ROOT / "examples/after.json")
    assert describe(old, "Report")["dispatch"]["render"]["calls"] == ["Report", "Stamp", "Preview"]
    assert describe(new, "Report")["dispatch"]["footer"]["calls"] == ["Stamp", "Document"]
    assert cli(["diff", "examples/before.json", "examples/before.json", "Report", "--fail-on-change"], 0)["changed"] is False
    assert "unknown receiver" in cli(["diff", "examples/before.json", "examples/after.json", "Absent"], 2)
    assert_certificate(cli(["inspect", "examples/conflict.json", "PrintAndArchive"], 1)["error"])
    dependency_cycle = declarations({"classes": {"Left": {"bases": ["Right"]}, "Right": {"bases": ["Left"]}}})
    error = describe(dependency_cycle, "Left")["error"]
    assert error == {"kind": "inheritance_cycle", "cycle": ["Left", "Right", "Left"]}
    for invalid in [
        {"object": {}}, {"Leaf": {"bases": ["Missing"]}}, {"Leaf": {"bases": ["object", "object"]}},
        {"Leaf": {"methods": {"draw": "maybe"}}}, {"Leaf": {"methods": {"__str__": "super"}}},
        {"Leaf": {"base": ["object"]}}
    ]:
        try:
            declarations({"classes": invalid})
        except ValueError:
            continue
        raise AssertionError(invalid)


if __name__ == "__main__":
    verify_examples()
    print("PASS: CLI replay, version comparison, conflict certificates and invalid input")
    print("Python", sys.version.split()[0], "oracle", json.dumps(python_oracle(), sort_keys=True))
