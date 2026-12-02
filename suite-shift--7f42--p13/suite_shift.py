#!/usr/bin/env python3
"""Compare the installability of a binary package across exact package migrations."""
import argparse
import hashlib
import itertools
import json
import os
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path

from debmodel import Universe, read

MAX_BATCH = 12


def migrate(before, after, names):
    mixed = before.copy()
    for name in names:
        if name in after:
            mixed[name] = after[name]
        else:
            mixed.pop(name, None)
    return mixed


def changed(before, after):
    return sorted(n for n in before.keys() | after.keys() if before.get(n) != after.get(n))


def changes_only(names, available):
    if len(set(names)) != len(names) or set(names) - set(available):
        raise ValueError("expected distinct changed binary names; available: " + ", ".join(available))
    return sorted(names)


def classify(old, new):
    return {(True, False): "regression", (True, True): "installable",
            (False, False): "initially-broken", (False, True): "repaired"}[old, new]


def witness_issues(before, mixed, witness, essential):
    """Re-evaluate the baseline witness names with package versions from the mixed state."""
    names = set(witness)
    present = names & mixed.keys()
    universe = Universe(mixed)
    issues = [{"kind": "removed", "package": n, "before_version": witness[n]}
              for n in sorted(names - present)]
    if essential:
        issues.extend({"kind": "essential-missing", "package": n} for n in sorted(mixed.keys() - names)
                      if mixed[n].essential)
    for n in sorted(present):
        p = mixed[n]
        for group in p.needs:
            if present.intersection(universe.candidates(group)):
                continue
            # Print currently offered versions even if they do not satisfy the clause.
            # A missing version in Provides is deliberately represented as JSON null.
            old_satisfiers = sorted(q for q in names
                                    if any(before[q].satisfies(atom) for atom in group))
            offered = sorted({(atom.name, pkg, version or "") for atom in group
                              for pkg, version in universe.offers.get(atom.name, ())})
            issues.append({"kind": "dependency", "package": n, "requires": list(map(str, group)),
                           "baseline_satisfiers": {q: witness[q] for q in old_satisfiers},
                           "current_offers": [{"name": key, "package": pkg, "version": version or None}
                                              for key, pkg, version in offered]})
        for atom in p.conflicts:
            for clash in sorted((present - {n}).intersection(universe.candidates([atom]))):
                issues.append({"kind": "conflict", "package": n, "relation": str(atom), "other": clash})
    return issues


def minimal_repairs(mask, batch, table):
    """Find every inclusion-minimal additional migration that restores this failed state."""
    free = [i for i in range(len(batch)) if not mask & (1 << i)]
    repairs = []
    for size in range(1, len(free) + 1):
        for indices in itertools.combinations(free, size):
            extra = sum(1 << i for i in indices)
            if table[mask | extra]["ok"] and not any(extra & r == r for r in repairs):
                repairs.append(extra)
    return [{"extra_mask": r, "apply_additional": [n for i, n in enumerate(batch) if r & (1 << i)],
             "restored_mask": mask | r} for r in repairs]


def analyze(before, after, target, batch, essential):
    if len(batch) > MAX_BATCH:
        raise ValueError(f"{len(batch)} changes exceeds exact limit {MAX_BATCH}; select --batch")
    table, minimal, endpoints = {}, [], {}
    last = (1 << len(batch)) - 1
    for size in range(len(batch) + 1):
        for indices in itertools.combinations(range(len(batch)), size):
            mask = sum(1 << i for i in indices)
            subset = [batch[i] for i in indices]
            result = Universe(migrate(before, after, subset)).solve(target, essential)
            table[mask] = {"mask": mask, "ok": result["ok"], "states": result["states"]}
            if mask in (0, last):
                endpoints[mask] = result
            if mask and endpoints[0]["ok"] and not result["ok"]:
                # All smaller sizes are already evaluated. Any failed strict subset
                # contains a previously recorded inclusion-minimal failure.
                if not any(mask & item["mask"] == item["mask"] for item in minimal):
                    minimal.append({"mask": mask, "apply": subset,
                                    "proper_subsets_installable": (1 << size) - 1,
                                    "reason_samples": result["reason_samples"]})
    for cause in minimal:
        mixed = migrate(before, after, cause["apply"])
        cause["baseline_witness_issues"] = witness_issues(before, mixed, endpoints[0]["plan"], essential)
        cause["minimal_forward_repairs"] = minimal_repairs(cause["mask"], batch, table)
    return {"status": classify(endpoints[0]["ok"], endpoints[last]["ok"]),
            "batch": batch, "before": endpoints[0], "after_batch": endpoints[last],
            "minimal_failures": minimal, "queries": len(table),
            "subsets": [table[i] for i in sorted(table)]}


def publish(outputs, inputs):
    """Stage every file before replacing any. Restore old files on an ordinary publish error."""
    protected = list(inputs)
    for path, _ in outputs:
        if path is None:
            continue
        if any(os.path.realpath(path) == os.path.realpath(other) or
               (path.exists() and other.exists() and path.samefile(other)) for other in protected):
            raise ValueError(f"{path}: output aliases an input or another output")
        if not path.parent.is_dir():
            raise ValueError(f"{path}: output directory does not exist")
        if os.path.lexists(path) and not path.is_file():
            raise ValueError(f"{path}: expected a regular file destination")
        protected.append(path)

    with ExitStack() as cleanup:
        staged = []
        for path, data in outputs:
            if path is None:
                continue
            temp = Path(cleanup.enter_context(tempfile.TemporaryDirectory(dir=path.parent)))
            new = temp / "new"
            new.write_text(data, encoding="utf-8")
            old = None
            if os.path.lexists(path) and len(outputs) > 1:
                old = temp / "old"
                os.link(path, old, follow_symlinks=False)
            staged.append((path, new, old))
        published = []
        try:
            for path, new, old in staged:
                os.replace(new, path)
                published.append((path, old))
            for path, data in outputs:
                if path is None:
                    sys.stdout.write(data)
                    sys.stdout.flush()
        except OSError:
            for path, old in reversed(published):
                if old is None:
                    path.unlink()
                else:
                    os.replace(old, path)
            raise


def run(args):
    before, after = read(args.before, args.arch), read(args.after, args.arch)
    available = changed(before, after)
    if args.target not in before and args.target not in after:
        raise ValueError(f"unknown target {args.target!r} in both indexes")
    base = {"schema": "suiteshift/1", "target": args.target, "architecture": args.arch,
            "essential": "include" if args.include_essential else "ignore",
            "input_sha256": [hashlib.sha256(p.read_bytes()).hexdigest() for p in (args.before, args.after)]}
    outputs = []
    if args.command == "compare":
        batch = available if args.batch is None else changes_only(args.batch, available)
        base.update(analyze(before, after, args.target, batch, args.include_essential))
    else:
        names = changes_only(args.apply, available)
        mixed = migrate(before, after, names)
        base.update({"apply": names, "result": Universe(mixed).solve(args.target, args.include_essential)})
        if args.export:
            content = "\n\n".join(mixed[n].stanza() for n in sorted(mixed)) + "\n"
            outputs.append((args.export, content))
    outputs.append((args.output, json.dumps(base, indent=2, ensure_ascii=False) + "\n"))
    publish(outputs, [args.before, args.after])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    subs = cli.add_subparsers(dest="command", required=True)
    for command, help_text in (("compare", "enumerate the migration lattice and report every minimal failure"),
                               ("replay", "solve one counterfactual and export its modeled binary index")):
        p = subs.add_parser(command, help=help_text)
        p.add_argument("before", type=Path, help="baseline Packages[.gz|.xz]")
        p.add_argument("after", type=Path, help="source of migrated stanzas")
        p.add_argument("target", help="concrete binary package name")
        p.add_argument("--arch", default="amd64")
        p.add_argument("--include-essential", action="store_true", help="require all Essential: yes packages")
        p.add_argument("-o", "--output", type=Path, help="write JSON atomically to this file")
        if command == "compare":
            p.add_argument("--batch", nargs="+", help="migrate only these distinct changed binary names")
        else:
            p.add_argument("--apply", nargs="*", default=[], help="names migrated from after onto before")
            p.add_argument("--export", type=Path, help="write equivalent normalized Packages for Dose")
    try:
        run(cli.parse_args())
    except (ValueError, OSError, EOFError) as exc:
        cli.exit(2, f"suiteshift: {exc}\n")


if __name__ == "__main__":
    main()
