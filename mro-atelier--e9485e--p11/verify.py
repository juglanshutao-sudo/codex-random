"""Verify all examples, conflict proofs, and a generated family against actual Python classes."""
import json
import random
import subprocess
import sys
from pathlib import Path

from atelier import declarations, describe, impact, read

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



def native_upgrade_view(path):
    """The library fixture lists parents before children. Execute each real class separately."""
    inputs = json.loads(path.read_text())["classes"]
    registry, result = {"object": object}, {}
    for name, body in inputs.items():
        attrs = {m: python_method(registry, name, m, mode) for m, mode in body.get("methods", {}).items()}
        bases = tuple(registry[b] for b in body.get("bases", []))
        try:
            cls = type(name, bases, attrs)
        except TypeError:
            result[name] = "invalid", None, None
            continue
        registry[name] = cls
        trace = []
        try:
            cls().render(trace)
        except AttributeError:
            pass
        result[name] = "ok", [c.__name__ for c in cls.__mro__], trace
    return result


def verify_impact():
    files = ["examples/library-before.json", "examples/library-after.json"]
    report = cli(["impact", *files, "--fail-on-change"], 1)
    assert report == json.loads((ROOT / "evidence/v3/library-impact.json").read_text())
    old, new = [native_upgrade_view(ROOT / f) for f in files]
    expected = sorted(k for k in old if old[k] != new[k])
    receivers = report["receivers_changed"]
    assert [item["class"] for item in receivers] == expected == ["Combined", "Layout", "Manual", "Sheet"]
    assert report["candidate_count"] == 4 and report["outside_closure_count"] == 5
    assert report["declarations_changed"][0]["bases"]["reordered_only"] is True
    for rec in receivers:
        name = rec["class"]
        for native, version in ((old, "before"), (new, "after")):
            status, mro, trace = native[name]
            assert rec[version]["status"] == status and rec[version].get("mro") == mro
            for delta in rec["dispatch_changes"]:
                run = delta[version]
                assert (run["calls"] if run is not None else None) == trace
        assert bool(rec["dispatch_changes"]) == (old[name][2] != new[name][2])
    assert not cli(["impact", files[0], files[0], "--fail-on-change"], 0)["changed"]
    # An override can hide a method-only change even inside the dependency closure.
    left = {"Base": {"methods": {"tag": "return"}}, "Hide": {"bases": ["Base"], "methods": {"tag": "return"}},
            "Inherited": {"bases": ["Base"]}, "Retired": {"bases": ["Base"]}, "Elsewhere": {}}
    right = {**left, "Base": {"methods": {"tag": "super"}}, "Introduced": {"bases": ["Base"]}}
    del right["Retired"]
    result = impact(declarations({"classes": left}), declarations({"classes": right}))
    assert result["unchanged_candidates"] == ["Hide"] and result["outside_closure_count"] == 1
    statuses = {r["class"]: (r["before"]["status"], r["after"]["status"]) for r in result["receivers_changed"]}
    assert statuses == {"Base": ("ok", "ok"), "Inherited": ("ok", "ok"),
                        "Introduced": ("absent", "ok"), "Retired": ("ok", "absent")}
    return expected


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
    print("PASS: impact vs CPython across 9 receivers", verify_impact())
    print("PASS: override masking, method-only changes, absent and newly introduced receiver, no-change gate")
