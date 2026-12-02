#!/usr/bin/env python3
"""Differential installability experiments; CSV and JSON artifacts in a chosen directory."""
import argparse
import csv
import hashlib
import itertools
import json
import os
import platform
import random
import re
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from debmodel import Universe, parse, read
from suite_shift import analyze, changed, migrate


def dump_csv(file, columns, rows):
    with file.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(rows)


def random_suite(seed, size):
    rng = random.Random(seed)
    names = [f"pkg-{i}" for i in range(size)]
    vocab = names + ["virtual-a", "virtual-b", "unavailable"]

    def atom():
        key = rng.choice(vocab)
        test = rng.choice(["", "", "=", ">=", "<<"])
        return (key, test, rng.randrange(1, 4))

    rows = []
    for i, name in enumerate(names):
        version = rng.randrange(1, 4)
        offers = [(name, version)]
        if rng.random() < .55:
            offers.append((rng.choice(vocab[size:size+2]), rng.choice([None, 1, 2, 3])))
        needs = [[atom() for _ in range(rng.choice([1, 1, 2]))] for _ in range(rng.randrange(3))]
        conflicts = [atom()] if rng.random() < .37 else []
        rows.append((name, version, offers, needs, conflicts, i == 0))
    return rows


def render(rows):
    def fmt(atom):
        name, test, v = atom
        return f"{name} ({test} {v})" if test else name
    result = []
    for name, ver, offers, needs, conflicts, essential in rows:
        lines = [f"Package: {name}", f"Version: {ver}", "Architecture: amd64"]
        if essential:
            lines.append("Essential: yes")
        if len(offers) > 1:
            p, pv = offers[1]
            lines.append("Provides: " + (f"{p} (= {pv})" if pv else p))
        if needs:
            lines.append("Depends: " + ", ".join(" | ".join(map(fmt, g)) for g in needs))
        if conflicts:
            lines.append("Conflicts: " + ", ".join(map(fmt, conflicts)))
        result.append("\n".join(lines))
    return "\n\n".join(result) + "\n"


def brute(rows, essentials):
    # Independent numeric fixture evaluator. Compile literal provider membership into
    # bits and enumerate every subset; there is no call to the search or its parser.
    def providers(atom):
        name, op, threshold = atom
        mask = 0
        for i, row in enumerate(rows):
            for key, value in row[2]:
                if key != name:
                    continue
                if not op or (value is not None and
                              {"=": value == threshold, ">=": value >= threshold,
                               "<<": value < threshold}[op]):
                    mask |= 1 << i
        return mask

    deps, conflicts = [], []
    for i, row in enumerate(rows):
        groups = []
        for group in row[3]:
            union = 0
            for atom in group:
                union |= providers(atom)
            groups.append(union)
        deps.append(groups)
        clash = 0
        for atom in row[4]:
            clash |= providers(atom)
        conflicts.append(clash & ~(1 << i))
    required = sum(1 << i for i, row in enumerate(rows) if essentials and row[5])
    valid = set()
    for mask in range(1 << len(rows)):
        if mask & required != required:
            continue
        if all(not mask & (1 << i) or
               (not mask & conflicts[i] and all(mask & g for g in deps[i])) for i in range(len(rows))):
            valid.add(mask)
    return valid


def generated(out):
    samples = []
    for seed in range(40):
        size = 8 + seed % 5
        rows = random_suite(41309 + seed, size)
        universe = Universe(parse(render(rows)))
        for essentials in [False, True]:
            valid = brute(rows, essentials)
            for i, row in enumerate(rows):
                expected = any(m & (1 << i) for m in valid)
                start = time.perf_counter_ns()
                result = universe.solve(row[0], essentials)
                elapsed = time.perf_counter_ns() - start
                plan = result.get("plan", {})
                bits = sum(1 << j for j, r in enumerate(rows) if r[0] in plan)
                assert result["ok"] == expected, (seed, essentials, row, result)
                if expected:
                    assert bits in valid and bits & (1 << i)
                    assert all(plan[r[0]] == str(r[1]) for r in rows if r[0] in plan)
                samples.append((41309 + seed, size, int(essentials), row[0], int(expected),
                                int(result["ok"]), bits, result["states"], elapsed))
    dump_csv(out / "generated.csv",
             ["seed", "packages", "require_essential", "target", "brute_ok", "search_ok",
              "plan_mask", "search_states", "search_ns"], samples)
    return {"queries": len(samples), "ok": sum(row[4] for row in samples)}


def migration(out):
    base = ROOT / "examples/lab"
    before, after = (read(base / f"{s}.Packages", "amd64") for s in ("before", "after"))
    batch = changed(before, after)
    report = analyze(before, after, "workbench", batch, False)
    samples, fails = [], set()
    for r in report["subsets"]:
        applied = {n for i, n in enumerate(batch) if r["mask"] & (1 << i)}
        a, b, c = (n in applied for n in ("sw-a", "sw-b", "sw-c"))
        ok = (not a or b != c) and not {"engine-one", "engine-two"} <= applied
        assert ok == r["ok"]
        if not ok:
            fails.add(r["mask"])
        samples.append((r["mask"], " ".join(sorted(applied)), int(ok), int(r["ok"])))
    exact = {m for m in fails if all(s == m or s & m != s for s in fails)}
    assert exact == {r["mask"] for r in report["minimal_failures"]}
    dump_csv(out / "lattice.csv", ["mask", "apply", "formula_ok", "search_ok"], samples)
    return {"queries": len(samples), "minimal_masks": sorted(exact)}


def dose_comparison(out, dose):
    base = ROOT / "examples/real"
    paths = [base / f"{s}.Packages" for s in ("bookworm", "trixie")]
    old, new = [read(p, "amd64") for p in paths]
    def original(path):
        return {r.splitlines()[0].split()[1]: r for r in path.read_text().strip().split("\n\n")}
    orig_old, orig_new = map(original, paths)
    batch = changed(old, new)
    lines = []
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "Packages"
        for bits in range(1 << len(batch)):
            applied = [n for i, n in enumerate(batch) if bits & (1 << i)]
            # Dose receives the selected original stanzas, independent of model normalization.
            selected = {n: (orig_new if n in applied else orig_old)[n] for n in orig_old.keys() | orig_new
                        if n in (orig_new if n in applied else orig_old)}
            path.write_text("\n\n".join(selected[n] for n in sorted(selected)) + "\n")
            call = subprocess.run([dose, "--deb-native-arch=amd64", "--deb-ignore-essential",
                                   "-f", "-s", str(path)], capture_output=True, text=True)
            if call.returncode not in (0, 1):
                raise RuntimeError(call.stderr + call.stdout)
            oracle = dict(re.findall(r"  package: (\S+)\n(?:[^\n]*\n)*?  status: (ok|broken)", call.stdout))
            assert set(oracle) == selected.keys(), (applied, call.stdout)
            mixed = Universe(migrate(old, new, applied))
            for n in sorted(selected):
                result = mixed.solve(n)
                assert result["ok"] == (oracle[n] == "ok"), (applied, n, result, oracle[n])
                lines.append((bits, " ".join(applied), n, oracle[n], int(result["ok"]), result["states"]))
    dump_csv(out / "dose.csv", ["mask", "apply", "target", "dose_status", "search_ok", "search_states"], lines)
    return {"batch": batch, "universes": 1 << len(batch), "queries": len(lines),
            "ok": sum(row[4] for row in lines),
            "version": subprocess.check_output([dose, "--version"], text=True).strip()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--dose", default="dose-debcheck")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    summary = {"python": platform.python_version(), "system": platform.system(), "machine": platform.machine()}
    for label, job in [("exhaustive", generated), ("migration", migration),
                       ("dose", lambda out: dose_comparison(out, args.dose))]:
        start = time.monotonic()
        summary[label] = job(args.out)
        summary[label]["seconds"] = round(time.monotonic() - start, 5)
    summary["peak_process_kib_linux"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    summary["peak_child_kib_linux"] = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    summary["input_hashes"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in sorted((ROOT / "examples/real").glob("*.Packages"))}
    result = json.dumps(summary, indent=2) + "\n"
    (args.out / "summary.json").write_text(result)
    print(result, end="")


if __name__ == "__main__":
    main()
