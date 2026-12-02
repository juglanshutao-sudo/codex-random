#!/usr/bin/env python3
"""Content-traced local asset builds. Python 3.9+, POSIX."""
import argparse
from contextlib import contextmanager
import fcntl
from graphlib import CycleError, TopologicalSorter
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import uuid

from assets import BuildError, ENGINE, LIMIT, apply, digest, disjoint, encode, load_json, local_name, validate

STORE = ".rebuild-trace"
PUBLIC = "dist"
SIGNATURE = b"Rebuild Trace generation store v1\n"
GEN = re.compile(r"g-[0-9a-f]{32}")


def read_file(base, name, missing=False):
    path = base
    for part in name.split("/"):
        path = path / part
        if path.is_symlink():
            raise BuildError(f"unexpected symlink at {path}")
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            raise BuildError(f"expected a regular file at {path}")
        with path.open("rb") as stream:
            data = stream.read(LIMIT + 1)
    except FileNotFoundError:
        if missing:
            return None
        raise BuildError(f"missing input {name}") from None
    if len(data) > LIMIT:
        raise BuildError(f"{name} exceeds 32 MiB")
    return data


@contextmanager
def project_lock(root, write):
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX if write else fcntl.LOCK_SH)
        yield
    finally:
        os.close(fd)


def read_rules(root, filename, wanted):
    spec = load_json(read_file(root, filename))
    if not isinstance(spec, dict) or set(spec) != {"version", "default", "rules"} or type(spec["version"]) is not int or spec["version"] != 1:
        raise BuildError("manifest requires version 1, default and rules")
    rules, default = spec["rules"], spec["default"]
    if not isinstance(rules, dict) or not rules or len(rules) > 1000:
        raise BuildError("rules must name 1–1000 outputs")
    disjoint([local_name(n) for n in rules])
    graph = {}
    for name, rule in rules.items():
        validate(rule)
        graph[name] = []
        for ref in rule["inputs"]:
            kind, _, path = ref.partition(":")
            local_name(path)
            if kind == "target" and path in rules:
                graph[name].append(path)
            elif kind != "file" or path.split("/")[0] in {STORE, PUBLIC}:
                raise BuildError(f"{name}: invalid reference {ref!r}")
    try:
        order = list(TopologicalSorter(graph).static_order())
    except CycleError as error:
        raise BuildError("dependency cycle: " + " -> ".join(error.args[1])) from None
    if not isinstance(default, list) or not default or not all(isinstance(n, str) and n in rules for n in default):
        raise BuildError("default must name existing targets")
    wanted = wanted or default
    for name in wanted:
        if name not in rules:
            raise BuildError(f"unknown target {name!r}")
    closure = set(wanted)
    for name in reversed(order):
        if name in closure:
            closure.update(graph[name])
    return rules, [n for n in order if n in closure], list(dict.fromkeys(wanted))


def active(root, filename):
    store, public = root / STORE, root / PUBLIC
    if store.is_symlink() or (store.exists() and read_file(store, "owner", True) != SIGNATURE):
        raise BuildError(f"{STORE} is not an owned build store")
    if not public.is_symlink():
        if public.exists():
            raise BuildError(f"{PUBLIC} already exists and is not a managed link")
        return None, {}
    parts = os.readlink(public).split("/")
    if len(parts) != 3 or parts[0] != STORE or not GEN.fullmatch(parts[1]) or parts[2] != "assets":
        raise BuildError(f"{PUBLIC} points outside the build store")
    gen = store / parts[1]
    if gen.is_symlink() or (gen / "assets").is_symlink() or not (gen / "assets").is_dir():
        raise BuildError("invalid published generation")
    book = load_json(read_file(gen, "ledger.json"))
    if not isinstance(book, dict) or book.get("manifest") != filename or not isinstance(book.get("records"), dict):
        raise BuildError("published ledger does not match this manifest")
    for name, item in book["records"].items():
        local_name(name)
        if (not isinstance(item, dict) or set(item) != {"rule", "inputs", "output"} or
                not all(isinstance(item[k], str) for k in ("rule", "output")) or not isinstance(item["inputs"], dict)):
            raise BuildError("invalid published ledger record")
    return gen, book["records"]


def evaluate(root, rules, order, gen, records):
    sources, built, staged, events = {}, {}, {}, []
    updated = {n: r for n, r in records.items() if n in rules}
    for name in order:
        rule, prior = rules[name], records.get(name)
        fingerprint = digest(encode([ENGINE, rule]))
        blocks, inputs = [], {}
        try:
            for ref in rule["inputs"]:
                kind, path = ref.split(":", 1)
                if kind == "file" and path not in sources:
                    source = read_file(root, path)
                    sources[path] = source, digest(source)
                data, h = sources[path] if kind == "file" else built[path]
                blocks.append(data)
                inputs[ref] = h
            old = read_file(gen / "assets", name, True) if prior else None
            observed = digest(old) if old is not None else None
            reasons = []
            if prior is None:
                reasons.append("first build")
            else:
                if fingerprint != prior["rule"]:
                    reasons.append("rule changed")
                for ref, h in inputs.items():
                    if prior["inputs"].get(ref) != h:
                        reasons.append(f"input changed: {ref}")
                if old is None:
                    reasons.append("output missing")
                elif observed != prior["output"]:
                    reasons.append("output modified")
            if reasons:
                result = apply(rule["action"], blocks)
                staged[name] = result
            else:
                result = old
            h = digest(result) if reasons else observed
            built[name] = result, h
            updated[name] = {"rule": fingerprint, "inputs": inputs, "output": h}
            previous = prior["output"] if prior else None
            previous_inputs = prior["inputs"] if prior else {}
            changed_inputs = {ref: {"before": previous_inputs.get(ref), "after": inputs.get(ref)}
                              for ref in sorted(inputs.keys() | previous_inputs.keys())
                              if inputs.get(ref) != previous_inputs.get(ref)}
            events.append({"target": name, "status": "rebuild" if reasons else "reuse",
                           "reasons": reasons, "sha256": h, "bytes": len(result),
                           "previous_sha256": previous, "observed_sha256": observed,
                           "output_change": "created" if previous is None else "same" if previous == h else "changed",
                           "rule_sha256": fingerprint, "previous_rule_sha256": prior["rule"] if prior else None,
                           "input_changes": changed_inputs,
                           "dependencies": list(dict.fromkeys(ref[7:] for ref in inputs if ref.startswith("target:")))})
        except (ValueError, UnicodeError, OSError, RecursionError) as error:
            raise BuildError(f"{name}: {error}") from error
    return updated, staged, events


def carried_bytes(prior, name, record):
    """Only publish inherited bytes that still match their committed identity."""
    data = read_file(prior / "assets", name, True)
    if data is None or digest(data) != record["output"]:
        condition = "missing" if data is None else "modified"
        raise BuildError(f"cannot carry {name}: committed output {condition}; also select {name} to rebuild it")
    return data


def publish(root, filename, prior, records, staged, receipt):
    store = root / STORE
    token = uuid.uuid4().hex
    # Assemble the first store privately to survive an interruption before the owner marker.
    if not store.exists():
        init = root / f".rebuild-init-{token}"
        init.mkdir()
        (init / "owner").write_bytes(SIGNATURE)
        init.rename(store)
    gen = store / f"g-{token}"
    assets = gen / "assets"
    assets.mkdir(parents=True)
    candidate = store / f"next-{token}"
    try:
        for name in records:
            data = staged.get(name)
            if data is None:
                data = carried_bytes(prior, name, records[name])
            destination = assets / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
        metadata = {"ledger.json": {"manifest": filename, "records": records}, "receipt.json": receipt}
        for name, document in metadata.items():
            data = encode(document)
            if len(data) > LIMIT:
                raise BuildError(f"{name} exceeds 32 MiB; reduce the number of declared inputs")
            (gen / name).write_bytes(data)
        candidate.symlink_to(f"{STORE}/{gen.name}/assets")
        os.replace(candidate, root / PUBLIC)
    except BaseException:
        # A signal may arrive immediately after the successful replace.
        if not (root / PUBLIC).is_symlink() or os.readlink(root / PUBLIC) != f"{STORE}/{gen.name}/assets":
            shutil.rmtree(gen, ignore_errors=True)
        raise
    finally:
        candidate.unlink(missing_ok=True)
    for item in store.iterdir():
        if item != gen and item != prior and GEN.fullmatch(item.name) and item.is_dir() and not item.is_symlink():
            shutil.rmtree(item, ignore_errors=True)
        elif re.fullmatch(r"next-[0-9a-f]{32}", item.name) and item.is_symlink():
            item.unlink(missing_ok=True)


def run(manifest, wanted, write):
    root = manifest.parent.resolve()
    with project_lock(root, write):
        rules, order, selection = read_rules(root, manifest.name, wanted)
        gen, old = active(root, manifest.name)
        records, staged, events = evaluate(root, rules, order, gen, old)
        removed = sorted(set(old) - set(records))
        receipt = {"selection": selection, "targets": events, "removed": removed}
        if staged or removed or (gen and not (gen / "receipt.json").exists()):
            if write:
                publish(root, manifest.name, gen, records, staged, receipt)
            else:
                for name in records.keys() - staged.keys():
                    carried_bytes(gen, name, records[name])
    return {"mode": "build" if write else "explain", **receipt}


def trace(manifest, wanted):
    root = manifest.parent.resolve()
    with project_lock(root, False):
        gen, _ = active(root, manifest.name)
        if gen is None:
            raise BuildError("no published build to trace")
        raw = read_file(gen, "receipt.json", True)
        if raw is None:
            raise BuildError("older generation has no receipt; run build once to record current decisions")
        receipt = load_json(raw)
    events = receipt["targets"]
    if wanted:
        closure = set(wanted)
        known = {e["target"] for e in events}
        if closure - known:
            names = ", ".join(sorted(closure - known))
            raise BuildError(f"outside last published selection: {names}; available: {', '.join(sorted(known))}")
        for event in reversed(events):
            if event["target"] in closure:
                closure.update(event["dependencies"])
        events = [event for event in events if event["target"] in closure]
    return {"mode": "trace", **receipt, "targets": events}


def show_trace(events):
    by_name = {e["target"]: e for e in events}
    for event in events:
        reasons = ", ".join(event["reasons"]) or "content matches"
        print(f'{event["status"]:7} {event["target"]}  {reasons}  [output {event["output_change"]}]')
        for ref, delta in event["input_changes"].items():
            before = (delta["before"] or "absent")[:12]
            after = (delta["after"] or "absent")[:12]
            print(f"          {ref}  {before} -> {after}")
        for dep in event["dependencies"]:
            source = by_name[dep]
            if source["status"] == "rebuild" and source["output_change"] == "same":
                print(f"          target:{dep} rebuilt to identical bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["build", "explain", "trace"])
    parser.add_argument("targets", nargs="*", help="output names; default comes from the manifest")
    parser.add_argument("-f", "--file", type=Path, default=Path("build.json"))
    parser.add_argument("--json", action="store_true", help="emit machine-readable decisions")
    args = parser.parse_intermixed_args()
    try:
        if args.mode == "trace":
            report = trace(args.file, args.targets)
        else:
            report = run(args.file, args.targets, args.mode == "build")
    except (ValueError, OSError, RecursionError) as error:
        print(f"rebuild: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        if args.mode == "trace":
            show_trace(report["targets"])
        else:
            for event in report["targets"]:
                print(f'{event["status"]:7} {event["target"]}  {", ".join(event["reasons"]) or "content matches"}')
        for name in report["removed"]:
            print(f"remove  {name}  rule removed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
