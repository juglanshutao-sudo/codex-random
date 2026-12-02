#!/usr/bin/env python3
"""Resolve local finite catalogs and verify saved locks or root conflicts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

from diagnosis import check_deduction, derive, describe


def need(condition, message):
    if not condition:
        raise ValueError(message)


def keys(obj, names, location):
    need(isinstance(obj, dict) and set(obj) == set(names),
         f"{location}: expected exactly {', '.join(names)}")


def label(value):
    return isinstance(value, str) and bool(value.strip())


def requirements(items, location):
    need(isinstance(items, list), f"{location}: expected requirement list")
    for i, item in enumerate(items):
        loc = f"{location}[{i}]"
        keys(item, ("package", "allow"), loc)
        need(label(item["package"]), f"{loc}.package: expected name")
        allowed = item["allow"]
        need(allowed == "*" or isinstance(allowed, list) and all(map(label, allowed)),
             f"{loc}.allow: expected '*' or a list of labels")
    return items


def index_catalog(catalog):
    need(isinstance(catalog, dict), "catalog: expected object mapping names to release lists")
    index = {}
    for name, releases in catalog.items():
        need(label(name) and isinstance(releases, list), f"catalog[{name!r}]: expected named release list")
        versions = {}
        for i, release in enumerate(releases):
            loc = f"catalog[{name!r}][{i}]"
            keys(release, ("label", "requires"), loc)
            version = release["label"]
            need(label(version), f"{loc}.label: expected version label")
            need(version not in versions, f"{loc}: duplicate version {version!r}")
            versions[version] = requirements(release["requires"], loc + ".requires")
        index[name] = versions
    return index


def accepts(allowed, version):
    return allowed == "*" or version in allowed


def search(index, roots):
    # Each branch owns its mutable maps. Domains contains only undecided
    # packages. Singleton requirements can advance arbitrarily far in place.
    stack = [({}, {}, list(reversed(roots)))]
    while stack:
        selected, domains, pending = stack.pop()
        while pending:
            edge = pending.pop()
            name, allowed = edge["package"], edge["allow"]
            if name in selected:
                if not accepts(allowed, selected[name]):
                    break
                continue
            candidates = domains.get(name)
            if candidates is None:
                candidates = tuple(index.get(name, ()))
            if allowed != "*":
                candidates = tuple(v for v in candidates if v in allowed)
            if not candidates:
                break
            if len(candidates) > 1:
                domains[name] = candidates
                continue
            version = candidates[0]
            selected[name] = version
            domains.pop(name, None)
            pending.extend(reversed(index[name][version]))
        else:
            if not domains:
                return selected
            name = min(domains, key=lambda n: (len(domains[n]), n))
            candidates = domains.pop(name)
            for version in reversed(candidates):
                branch = selected.copy()
                branch[name] = version
                stack.append((branch, domains.copy(), list(reversed(index[name][version]))))
    return None


def solve(catalog, roots):
    """Return the preferred feasible assignment, or None when unsatisfiable."""
    return search(index_catalog(catalog), requirements(roots, "roots"))


def digest(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("ascii")).hexdigest()


def header(catalog, roots):
    return {"schema": "version-cairn/1", "catalog_sha256": digest(catalog), "roots_sha256": digest(roots)}


def resolve(catalog, roots):
    index = index_catalog(catalog)
    requirements(roots, "roots")
    base = header(catalog, roots)
    selection = search(index, roots)
    if selection is not None:
        return dict(base, kind="lock", selection=selection)
    core = list(range(len(roots)))
    for i in range(len(roots)):
        trial = [n for n in core if n != i]
        if search(index, [roots[n] for n in trial]) is None:
            core = trial
    repairs = []
    for i in core:
        assignment = search(index, [roots[n] for n in core if n != i])
        repairs.append({"drop": i, "selection": assignment})
    return dict(base, kind="conflict", core=core, relaxations=repairs, diagnosis=derive(index, roots, core))


def check_selection(index, roots, selected):
    need(isinstance(selected, dict), "selection must be an object")
    reached = set()
    pending = list(roots)
    while pending:
        edge = pending.pop()
        name, allowed = edge["package"], edge["allow"]
        version = selected.get(name)
        need(label(version) and version in index.get(name, {}), f"{name!r}: missing or unknown selection")
        need(accepts(allowed, version), f"{name!r}: {version!r} fails requirement {allowed!r}")
        if name not in reached:
            reached.add(name)
            pending.extend(index[name][version])
    need(set(selected) == reached, "selection includes unreachable packages")


def verify(catalog, roots, artifact):
    index = index_catalog(catalog)
    requirements(roots, "roots")
    base = header(catalog, roots)
    need(isinstance(artifact, dict), "result must be an object")
    for key, value in base.items():
        need(artifact.get(key) == value, f"{key}: saved result does not match input")
    kind = artifact.get("kind")
    if kind == "lock":
        keys(artifact, (*base, "kind", "selection"), "lock")
        check_selection(index, roots, artifact["selection"])
    else:
        need(kind == "conflict", "unsupported result kind")
        fields = (*base, "kind", "core", "relaxations")
        if "diagnosis" in artifact:
            fields += ("diagnosis",)
        keys(artifact, fields, "conflict")
        core = artifact["core"]
        need(isinstance(core, list) and len(core) > 0 and
             all(type(i) is int and 0 <= i < len(roots) for i in core) and
             sorted(set(core)) == core, "invalid core root indices")
        deduced = "diagnosis" in artifact and check_deduction(index, roots, core, artifact["diagnosis"])
        if not deduced:
            need(search(index, [roots[i] for i in core]) is None, "claimed core is satisfiable")
        repairs = artifact["relaxations"]
        need(isinstance(repairs, list) and len(repairs) == len(core), "missing relaxation")
        for i, repair in zip(core, repairs):
            keys(repair, ("drop", "selection"), "relaxation")
            need(type(repair["drop"]) is int and repair["drop"] == i, "incorrect dropped root")
            check_selection(index, [roots[n] for n in core if n != i], repair["selection"])
    return True


def unique_pairs(pairs):
    obj = {}
    for k, v in pairs:
        need(k not in obj, f"duplicate JSON key {k!r}")
        obj[k] = v
    return obj


def read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs)
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def save(path, payload, inputs):
    for inp in inputs:
        need(path.resolve() != inp.resolve() and not (path.exists() and path.samefile(inp)),
             f"output aliases input {inp}")
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as f:
            tmp = Path(f.name)
            f.write(payload)
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cmds = cli.add_subparsers(dest="command", required=True)
    resolve_cmd = cmds.add_parser("resolve", help="emit a lock (exit 0) or a minimal conflict (exit 1)")
    verify_cmd = cmds.add_parser("verify", help="reopen and validate a saved result")
    explain_cmd = cmds.add_parser("explain", help="verify a conflict and print its dependency deductions")
    for cmd in (resolve_cmd, verify_cmd, explain_cmd):
        cmd.add_argument("catalog", type=Path)
        cmd.add_argument("roots", type=Path)
    resolve_cmd.add_argument("-o", "--output", type=Path, help="atomically replace this result file (default stdout)")
    for cmd in (verify_cmd, explain_cmd):
        cmd.add_argument("result", type=Path)
    args = cli.parse_args()
    try:
        catalog, roots = read(args.catalog), read(args.roots)
        if args.command in ("verify", "explain"):
            result = read(args.result)
            verify(catalog, roots, result)
            if args.command == "verify":
                print(f"Verified {result['kind']}.")
            else:
                need(result["kind"] == "conflict", "explain expects a conflict artifact")
                for line in describe(index_catalog(catalog), roots, result["core"], result.get("diagnosis")):
                    print(line)
            return 0
        result = resolve(catalog, roots)
        payload = json.dumps(result, indent=2, sort_keys=True) + "\n"
        if args.output is None:
            sys.stdout.write(payload)
        else:
            save(args.output, payload, (args.catalog, args.roots))
            print(f"Saved {result['kind']} to {args.output}", file=sys.stderr)
        return int(result["kind"] == "conflict")
    except (ValueError, OSError, RecursionError, RuntimeError) as exc:
        print(f"version-cairn: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
