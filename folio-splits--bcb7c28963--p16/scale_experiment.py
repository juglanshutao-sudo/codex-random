"""Measure the file-to-report CLI on a frozen inventory of real package paths."""
import argparse
from collections import defaultdict
from dataclasses import dataclass, field
import gzip
import hashlib
import importlib.metadata
import json
from pathlib import Path, PurePosixPath
import platform
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter

from splits import candidate_pairs

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "evidence" / "scale-paths.json.gz"
PACKAGES = ("matplotlib", "numpy", "pandas", "scipy", "sympy")


def installed_inventory():
    versions = {}
    paths = []
    for name in PACKAGES:
        distribution = importlib.metadata.distribution(name)
        versions[name] = distribution.version
        members = distribution.files or ()
        paths.extend(str(p) for p in members if p.suffix == ".py" and p.parts[0] == name)
    return {"packages": versions, "paths": sorted(paths)}


@dataclass
class Directory:
    files: list = field(default_factory=list)
    directories: dict = field(default_factory=dict)


def directory_tree(paths):
    root = Directory()
    by_name = {}
    for filename in paths:
        node = root
        directory = []
        for component in PurePosixPath(filename).parts[:-1]:
            directory.append(component)
            node = node.directories.setdefault(component, Directory())
            by_name["/".join(directory)] = node
        node.files.append(filename)
    return root, by_name


def quoted(value):
    return "'" + value.replace("'", "''") + "'"


def render(directory, edits, other=False):
    children = [render(subdir, edits, other) for subdir in directory.directories.values()]
    files = list(map(quoted, directory.files))
    if id(directory) in edits:
        # The first four direct files are a,b,c,d.  b or c moves into a cherry
        # with a. The anchor d stays at the parent in both versions.
        pair = [files.pop(2 if other else 1), files.pop(0)]
        children.append("(" + ",".join(pair) + ")")
    children.extend(files)
    if len(children) == 1:
        return children[0]
    return "(" + ",".join(children) + ")"


def timed_run(args):
    start = perf_counter()
    run = subprocess.run(args, text=True, capture_output=True, check=False)
    elapsed = perf_counter() - start
    if run.returncode:
        raise RuntimeError(f"command failed ({run.returncode}): {args!r}\n{run.stderr}")
    return elapsed, run.stdout.strip()


def audited_mode(prefix, trees, report_path, edits, shared, mode, repeats):
    options = ["--differences-only"] if mode == "differences_only" else []
    compare_times = []
    verify_times = []
    for _ in range(repeats):
        elapsed, _ = timed_run([*prefix, "compare", *trees, "--format", "json",
                                "--witness-limit", "12", *options, "-o", report_path])
        compare_times.append(elapsed)
        elapsed, verified = timed_run([*prefix, "verify", report_path, *trees])
        verify_times.append(elapsed)

    data = json.loads(report_path.read_bytes())
    assert data["counts"] == {
        "left": shared + edits, "right": shared + edits, "shared": shared,
        "left_only": edits, "right_only": edits, "incompatible_pairs": edits,
    }, data["counts"]
    assert data["rf"] == 2 * edits and data["relation"] == "incompatible"
    assert len(data["certificates"]) == min(edits, 12)
    assert len(data["splits"]) == (shared if mode == "full" else 0) + 2 * edits
    assert all(row["incompatible_partners"] == (row["present"] != "both")
               for row in data["splits"])
    return data, {
        "report_bytes": report_path.stat().st_size,
        "split_rows": len(data["splits"]),
        "compare_median_s": round(median(compare_times), 4),
        "verify_median_s": round(median(verify_times), 4),
        "verification": verified,
    }


def run_case(root, by_name, changed_dirs, shared, index, cli, outdir, repeats, full_only):
    trees = [outdir / "left.nwk", outdir / "right.nwk"]
    changed = {id(by_name[name]) for name in changed_dirs}
    for other, path in enumerate(trees):
        path.write_text(render(root, changed, bool(other)) + ";\n", encoding="utf-8")
    report = {"edited_directories": len(changed), "shared_splits": shared,
              "unique_per_side": len(changed), "possible_exclusive_pairs": len(changed) ** 2,
              "expected_rf": len(changed) * 2, "expected_incompatible_pairs": len(changed),
              "source_sha256": [hashlib.sha256(p.read_bytes()).hexdigest() for p in trees]}
    left_masks, right_masks = [], []
    for name in changed_dirs:
        a, b, c = by_name[name].files[:3]
        left_masks.append((1 << index[a]) | (1 << index[b]))
        right_masks.append((1 << index[a]) | (1 << index[c]))
    report["v3_candidate_pairs"] = sum(1 for _ in candidate_pairs(sorted(left_masks), sorted(right_masks)))
    full = None
    for mode in ["full"] if full_only else ["full", "differences_only"]:
        data, report[mode] = audited_mode([sys.executable, "-B", cli], trees, outdir / (mode + ".json"),
                                          len(changed), shared, mode, repeats)
        if mode == "full":
            full = data
        else:
            assert data["splits"] == [row for row in full["splits"] if row["present"] != "both"]
            assert data["certificates"] == full["certificates"]
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--refresh-manifest", action="store_true",
                   help="replace the frozen manifest using this machine's installed distribution records")
    p.add_argument("--cli", type=Path, default=HERE / "folio.py",
                   help="path to the implementation under test (can point at a previous release)")
    p.add_argument("--full-only", action="store_true", help="benchmark a baseline CLI without compact export")
    p.add_argument("--keep", type=Path, help="write the two pairs of trees and CLI reports under this directory")
    p.add_argument("--repeats", type=int, default=3, help="fresh CLI runs per mode (default 3)")
    args = p.parse_args()
    if args.repeats < 1:
        p.error("--repeats must be positive")
    if args.refresh_manifest:
        manifest = json.dumps(installed_inventory(), ensure_ascii=False, indent=1).encode()
        MANIFEST.write_bytes(gzip.compress(manifest, mtime=0))
    raw = gzip.decompress(MANIFEST.read_bytes())
    inventory = json.loads(raw)
    index = {name: i for i, name in enumerate(inventory["paths"])}
    root, by_name = directory_tree(inventory["paths"])
    eligible = sorted(name for name, d in by_name.items() if len(d.files) >= 4)
    # An interior directory survives unary contraction iff it has two or more
    # original children. Root has five branches; each surviving nonroot directory
    # contributes one shared nontrivial split.
    shared = sum(len(d.directories) + len(d.files) >= 2 for d in by_name.values())
    assert len(root.directories) >= 3 and len(eligible) >= 8
    sparse = [eligible[i * (len(eligible) - 1) // 7] for i in range(8)]
    result = {"python": platform.python_version(), "platform": platform.platform(),
              "cli_source_sha256": {name: hashlib.sha256((args.cli.parent / name).read_bytes()).hexdigest()
                                    for name in (args.cli.name, "newick.py", "splits.py")},
              "packages": inventory["packages"], "leaves": len(inventory["paths"]),
              "manifest_sha256_uncompressed": hashlib.sha256(raw).hexdigest(),
              "repeats_per_mode": args.repeats, "witness_limit": 12,
              "timings": "median wall seconds; fresh CLI processes, warm/cold filesystem cache uncontrolled",
              "data": "real installed module paths; directory hierarchy plus synthetic local four-leaf comparisons",
              "cases": {}}
    with tempfile.TemporaryDirectory() as tmp:
        base = args.keep if args.keep else Path(tmp)
        for name, selected in (("sparse", sparse), ("all_eligible", eligible)):
            outdir = base / name
            outdir.mkdir(parents=True, exist_ok=True)
            result["cases"][name] = run_case(root, by_name, selected, shared, index, args.cli.resolve(),
                                             outdir, args.repeats, args.full_only)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
