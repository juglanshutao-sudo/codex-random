#!/usr/bin/env python3
"""Symbol Floor • two-scenario Debian dependency replay."""
import argparse
from functools import cache, cmp_to_key
import json
from pathlib import Path
import re
import sys

from debian_symbols import PACKAGE, Snapshot, architecture, compare, diagnostic, version
from elf_refs import extract, package_references
from exports import publish


def load(path):
    return json.loads(path.read_text())


def pretty(value):
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def string(value):
    return isinstance(value, str) and bool(value.strip())


def scenario(path):
    data = load(path)
    required = ("name", "architecture", "snapshot", "manifest")
    if not isinstance(data, dict) or not all(string(data.get(k)) for k in required):
        raise ValueError(f"{path.name}: expected {', '.join(required)}")
    architecture(data["architecture"])
    floors = data.get("build_floors")
    if floors is not None:
        if not isinstance(floors, dict):
            raise ValueError(f"{path.name}: build_floors must be an object or null")
        for pkg, ver in floors.items():
            if not re.fullmatch(PACKAGE, pkg) or not string(ver):
                raise ValueError(f"{path.name}: invalid package floor for {pkg}")
            version(ver)
    refs = load(path.parent / data["manifest"])
    if not isinstance(refs, list):
        raise ValueError(f"{path.name}: manifest must be an array")
    for i, ref in enumerate(refs, 1):
        if (not isinstance(ref, dict) or not all(string(ref.get(k)) for k in ("binary", "symbol", "abi"))
                or "soname" not in ref or ref.get("binding") not in ("strong", "weak")
                or not (ref["soname"] is None or string(ref["soname"]))):
            raise ValueError(f"{data['manifest']} row {i}: invalid reference")
    return {**data, "build_floors": floors, "refs": refs,
            "source": (path.parent / data["snapshot"]).resolve()}


def highest(witnesses):
    if not witnesses:
        return None, []
    value = max((w["version"] for w in witnesses), key=cmp_to_key(compare))
    return value, [w for w in witnesses if compare(w["version"], value) == 0]


def evaluate(snapshot, refs, floors):
    issues = snapshot.issues.copy()
    weak = []
    packages = {}
    used = set()
    for ref in refs:
        soname = ref["soname"]
        lib = snapshot.libs.get(soname)
        key = ref["symbol"] + "@" + ref["abi"]
        rejected = weak if ref["binding"] == "weak" else issues
        if soname is None:
            rejected.append(diagnostic("provider_unknown", "no unique provider evidence", reference=ref))
            continue
        if lib is None:
            rejected.append(diagnostic("library_missing", "SONAME absent from snapshot", reference=ref))
            continue
        row = lib["symbols"].get(key)
        if row is None:
            inactive = lib["inactive"].get(key, [])
            rejected.append(diagnostic("architecture_excluded" if inactive else "symbol_missing",
                                       key, reference=ref, excluded=inactive))
            continue
        index = row["template"]
        if index >= len(lib["templates"]) or lib["templates"][index][0] is None:
            issues.append(diagnostic("unknown_template", f"{soname} template {index}", reference=ref,
                                     source=row["source"]))
            continue
        package, template_source = lib["templates"][index]
        witnesses = packages.setdefault(package, {"symbols": [], "build": []})
        witnesses["symbols"].append({**row, "reference": ref, "template_source": template_source})
        used.add((soname, package))

    for soname, package in sorted(used):
        meta = snapshot.libs[soname]["build"]
        for pkg, source in meta.get("build-depends-packages", meta.get("build-depends-package", [])):
            if floors is None:
                issues.append(diagnostic("build_unknown", "selected build constraints missing",
                                         package=package, dev_package=pkg, source=source))
            elif pkg in floors:
                packages[package]["build"].append({"dev_package": pkg, "version": floors[pkg],
                                                    "soname": soname, "source": source})
    results = {}
    for pkg, candidates in sorted(packages.items()):
        sym, witnesses = highest(candidates["symbols"])
        build, build_witnesses = highest(candidates["build"])
        order = compare(sym, build) if build else 1
        final = sym if order >= 0 else build
        results[pkg] = {"symbol_floor": sym, "symbol_witnesses": witnesses,
                        "matched_symbols": candidates["symbols"], "build_floor": build,
                        "build_witnesses": build_witnesses, "selected_build": candidates["build"],
                        "known_floor": final, "depends": f"{pkg} (>= {final})",
                        "driver": "symbols" if order > 0 else "build" if order < 0 else "both"}
    return {"status": "partial" if issues else "complete", "packages": results,
            "unresolved": issues, "unresolved_weak": weak}


def compare_scenarios(left, right, input_paths=None):
    pair = {"L": left, "R": right}
    report = {"format": "symbol-floor/1", "scenarios": {}, "cells": {}, "actual": {}}
    contexts = {}
    snapshots = cache(Snapshot)
    for side, sc in pair.items():
        report["scenarios"][side] = {k: sc[k] for k in ("name", "architecture", "snapshot", "manifest", "build_floors")}
        env = (sc["architecture"], json.dumps(sc["build_floors"], sort_keys=True))
        context = contexts.get(env)
        if context is None:
            contexts[env] = context = side
            for s, snap in pair.items():
                projected = snapshots(snap["source"], sc["architecture"])
                if input_paths is not None:
                    input_paths.extend((f"{s} snapshot/include", p) for p in projected.files)
                for m, manifest in pair.items():
                    key = f"{context}/{s}/{m}"
                    result = evaluate(projected,
                                      manifest["refs"], sc["build_floors"])
                    report["cells"][key] = {"context": context, "snapshot": s, "manifest": m, **result}
        report["actual"][side] = f"{context}/{side}/{side}"
    report["effects"] = []
    for context in contexts.values():
        for factor, start, end in (("snapshot", "L/L", "R/L"), ("manifest", "L/L", "L/R"),
                                   ("snapshot", "L/R", "R/R"), ("manifest", "R/L", "R/R")):
            a, b = f"{context}/{start}", f"{context}/{end}"
            old, new = report["cells"][a], report["cells"][b]
            for pkg in sorted(old["packages"].keys() | new["packages"].keys()):
                changes = {}
                for field in ("symbol_floor", "build_floor", "known_floor"):
                    left_value = old["packages"].get(pkg, {}).get(field)
                    right_value = new["packages"].get(pkg, {}).get(field)
                    if left_value is None or right_value is None:
                        changed = left_value != right_value
                    else:
                        changed = compare(left_value, right_value) != 0
                    if changed:
                        changes[field] = [left_value, right_value]
                if changes:
                    report["effects"].append({"factor": factor, "from": a, "to": b,
                                              "package": pkg, "changes": changes,
                                              "partial": "partial" in (old["status"], new["status"])})
    return report


def render(report):
    if not isinstance(report, dict) or report.get("format") != "symbol-floor/1":
        raise ValueError("expected a symbol-floor/1 report")
    out = ["SYMBOL FLOOR  /  符号依赖下限校样", ""]
    for side, sc in report["scenarios"].items():
        out.append(f"{side}  {sc['name']}  ·  {sc['architecture']}  ·  {sc['snapshot']}  ·  {sc['manifest']}")
    out.append("\n实景结果  /  Observed inputs")
    for side, actual in report["actual"].items():
        cell = report["cells"][actual]
        out.append(f"\n[{side}] {cell['status']}")
        for pkg, p in cell["packages"].items():
            out.append(f"  {p['depends']}  ·  来源 {p['driver']}  ·  符号 {p['symbol_floor']}  ·  构建 {p['build_floor'] or '—'}")
            for w in p["symbol_witnesses"]:
                r, loc = w["reference"], w["source"]
                out.append(f"    {r['binary']} → {r['soname']} {r['symbol']}@{r['abi']}  {loc['file']}:{loc['line']}")
            for w in p["build_witnesses"]:
                loc = w["source"]
                out.append(f"    {w['dev_package']} >= {w['version']}  {loc['file']}:{loc['line']}")
        for issue in cell["unresolved"] + cell["unresolved_weak"]:
            ref, loc = issue.get("reference", {}), issue.get("source", {})
            origin = f"{loc['file']}:{loc['line']}" if loc else ""
            out.append(f"    ? {issue['kind']}  {issue['detail']}  {ref.get('binary','')} {ref.get('symbol','')} {origin}".rstrip())
    out += ["\n交叉回放  /  固定架构与构建输入，各换一个因素",
            "环境 / 快照 / 清单     已知包级下限     完整性"]
    for key, cell in report["cells"].items():
        deps = ", ".join(p["depends"] for p in cell["packages"].values()) or "—"
        out.append(f"{key:20} {deps:36} {cell['status']}")
    out.append("\n逐因素变化  /  保持其余输入固定")
    for effect in report["effects"]:
        details = ", ".join(f"{k} {a or '—'} → {b or '—'}" for k, (a, b) in effect["changes"].items())
        suffix = "  [有未决项]" if effect["partial"] else ""
        out.append(f"  {effect['factor']}  {effect['from']} → {effect['to']}  {effect['package']}  {details}{suffix}")
    if not report["effects"]:
        out.append("  已知下限相同。")
    out.append("\npartial 表示尚有未决项，已知下限仅供核查。完整见证、包含链及各格错误可在 JSON 中查看。")
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="action", required=True)
    ex = cmd.add_parser("extract", help="import GNU readelf provider evidence")
    ex.add_argument("elf", type=Path)
    ex.add_argument("--label", help="binary identifier (defaults to basename)")
    ex.add_argument("-o", type=Path)
    ep = cmd.add_parser("extract-package", help="extract all dynamic ELF imports in a package staging tree")
    ep.add_argument("root", type=Path, help="package directory, e.g. debian/my-package")
    ep.add_argument("-o", type=Path, help="manifest destination outside the staged package")
    cp = cmd.add_parser("compare", help="replay left and right scenario JSON")
    cp.add_argument("left", type=Path)
    cp.add_argument("right", type=Path)
    cp.add_argument("--json", type=Path)
    cp.add_argument("--text", type=Path)
    rp = cmd.add_parser("render", help="reopen saved report without source files")
    rp.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "extract":
            result = pretty(extract(args.elf, args.label or args.elf.name))
            if args.o:
                publish([("-o", args.o, result)], [("elf", args.elf)])
            else:
                print(result, end="")
        elif args.action == "extract-package":
            if args.o and args.o.resolve().is_relative_to(args.root.resolve()):
                raise ValueError(f"path conflict: -o ({args.o}) is inside package root ({args.root})")
            refs, objects, inputs = package_references(args.root)
            result = pretty(refs)
            if args.o:
                publish([("-o", args.o, result)], inputs)
            else:
                print(result, end="")
            print(f"{objects} dynamic ELF objects, {len(refs)} imported references", file=sys.stderr)
        elif args.action == "render":
            print(render(load(args.report)), end="")
        else:
            left, right = scenario(args.left), scenario(args.right)
            inputs = [("left", args.left), ("right", args.right),
                      ("left manifest", args.left.parent / left["manifest"]),
                      ("right manifest", args.right.parent / right["manifest"])]
            report = compare_scenarios(left, right, inputs)
            output = render(report)
            outputs = []
            if args.json:
                outputs.append(("--json", args.json, pretty(report)))
            if args.text:
                outputs.append(("--text", args.text, output))
            publish(outputs, inputs)
            print(output, end="")
            if any(report["cells"][k]["status"] == "partial" for k in report["actual"].values()):
                return 2
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"symbol-floor: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
