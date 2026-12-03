"""Preview replacement of one existing raw BOLD JSON sidecar."""
import argparse
import csv
import hashlib
import json
import math
import os
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from inheritance import chains, entities, levels, matching_diagnostic


def decode(data, name):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"duplicate key {key!r}")
            result[key] = value
        return result

    def finite(token):
        number = float(token)
        if not math.isfinite(number):
            raise ValueError(f"non-finite number {token}")
        return number

    try:
        obj = json.loads(data.decode("utf-8"), object_pairs_hook=pairs,
                         parse_float=finite, parse_constant=finite)
        if not isinstance(obj, dict):
            raise ValueError("expected an object at the top level")
        # Unpaired UTF-16 escapes cannot be exported as UTF-8.
        json.dumps(obj, ensure_ascii=False).encode("utf-8")
        return obj
    except (UnicodeError, ValueError) as exc:
        raise ValueError(f"{name}: {exc}") from exc


def same(left, right):
    """JSON equality: booleans differ from numbers at any nesting depth."""
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(same(v, right[k]) for k, v in left.items())
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(same(a, b) for a, b in zip(left, right))
    if type(left) is bool or type(right) is bool:
        return left is right
    return left == right


def raw_directory(parts):
    if not parts:
        return True
    if not parts[0].startswith("sub-"):
        return False
    tail = parts[1:]
    if tail and tail[0].startswith("ses-"):
        tail = tail[1:]
    return tail in ((), ("func",))


def inventory(root):
    if not root.is_dir():
        raise ValueError(f"missing raw directory: {root}")
    description = root / "dataset_description.json"
    if not description.is_file() or description.is_symlink():
        raise ValueError("raw root needs a regular dataset_description.json")
    if decode(description.read_bytes(), description).get("DatasetType", "raw") != "raw":
        raise ValueError("selected dataset is not raw")
    scans, sidecars = [], defaultdict(dict)

    def on_error(exc):
        raise exc

    for directory, dirs, names in os.walk(root, onerror=on_error):
        folder = Path(directory)
        rel = folder.relative_to(root)
        dirs[:] = sorted(d for d in dirs if raw_directory((rel / d).parts)
                         and not (folder / d).is_symlink())
        for name in sorted(names):
            path = rel / name
            is_scan = rel.name == "func" and name.endswith(("_bold.nii", "_bold.nii.gz"))
            is_sidecar = name == "bold.json" or name.endswith("_bold.json")
            if not (is_scan or is_sidecar):
                continue
            actual = root / path
            if actual.is_symlink() or not actual.is_file():
                raise ValueError(f"need regular file: {path}")
            fields = entities(name)
            if is_scan:
                if fields.get("sub") != rel.parts[0][4:] or "task" not in fields:
                    raise ValueError(f"missing task or mismatched participant: {path}")
                session = rel.parts[1][4:] if len(rel.parts) == 3 else None
                if fields.get("ses") != session:
                    raise ValueError(f"mismatched session: {path}")
                scans.append(path)
            else:
                sidecars[rel][path] = fields
    if not scans:
        raise ValueError("no raw BOLD scans found")
    return sorted(scans), sidecars


def key_result(key, prior, later, targeted, target_changed):
    a, b = prior.get(key, []), later.get(key, [])
    outcome = "unchanged"
    if targeted:
        if bool(a) != bool(b) or (a and not same(a[-1]["value"], b[-1]["value"])):
            outcome = "value_changed"
        elif a and a[-1]["source"] != b[-1]["source"]:
            outcome = "source_only"
        elif target_changed:
            outcome = "protected"
    else:
        outcome = "out_of_scope"
    return {"key": key, "outcome": outcome, "before": a, "after": b}


def preview(root, target, proposal, key=None):
    scans, sidecars = inventory(root)
    if target not in sidecars.get(target.parent, {}):
        raise ValueError(f"target must be an existing raw BOLD sidecar relative to the root: {target}")
    if proposal.resolve().is_relative_to(root):
        raise ValueError("save the proposed sidecar outside the raw dataset")
    meta, hashes = {}, {}

    def read(path):
        if path not in meta:
            data = (root / path).read_bytes()
            meta[path] = decode(data, path)
            hashes[path.as_posix()] = hashlib.sha256(data).hexdigest()

    read(target)
    data = proposal.read_bytes()
    proposed = decode(data, proposal)
    old = meta[target]
    edited = {k for k in old.keys() | proposed.keys()
              if k not in old or k not in proposed or not same(old[k], proposed[k])}
    items = []
    for scan in scans:
        pool = {p: fields for d in scan.parents for p, fields in sidecars.get(d, {}).items()}
        groups = levels(scan, pool)
        paths = [p for group in groups for p in group]
        for path in paths:
            read(path)
        targeted = target in paths
        item = {"scan": scan.as_posix(), "target_applies": targeted,
                "groups": [[p.as_posix() for p in group] for group in groups]}
        if any(len(group) > 1 for group in groups):
            item.update(outcome="ambiguous", keys=[])
        else:
            prior = chains(groups, meta)
            later = chains(groups, {p: proposed if p == target else meta[p] for p in paths})
            keys = sorted(prior.keys() | later.keys()) if key is None else [key]
            details = [key_result(k, prior, later, targeted, k in edited) for k in keys]
            states = {r["outcome"] for r in details}
            outcome = next((s for s in ("value_changed", "source_only", "protected") if s in states),
                           "unchanged" if targeted else "out_of_scope")
            item.update(outcome=outcome, keys=details)
        items.append(item)
    return {"format": 1, "target": target.as_posix(), "filter_key": key,
            "target_diagnostic": matching_diagnostic(target, scans),
            "edited_keys": sorted(edited), "proposal": proposed,
            "proposal_sha256": hashlib.sha256(data).hexdigest(),
            "originals": {p.as_posix(): m for p, m in sorted(meta.items())},
            "original_sha256": hashes, "counts": dict(Counter(r["outcome"] for r in items)),
            "scans": items}


def export(report, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Reserve the destination exclusively. Stage the two files before publishing.
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".bids-preview-") as temp:
        stage = Path(temp)
        (stage / "impact.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                            encoding="utf-8")
        with (stage / "impact.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["scan", "scan_outcome", "key", "key_outcome", "before_chain_json",
                             "after_chain_json", "applicable_groups_json"])
            for scan in report["scans"]:
                for row in scan["keys"] or [None]:
                    writer.writerow([scan["scan"], scan["outcome"],
                                     row["key"] if row else "", row["outcome"] if row else "",
                                     json.dumps(row["before"], ensure_ascii=False) if row else "",
                                     json.dumps(row["after"], ensure_ascii=False) if row else "",
                                     json.dumps(scan["groups"], ensure_ascii=False)])
        dest.mkdir()
        try:
            stage.replace(dest)
        except OSError:
            dest.rmdir()
            raise


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw", type=Path, help="raw BIDS root")
    p.add_argument("target", type=Path, help="existing sidecar path relative to raw")
    p.add_argument("proposal", type=Path, help="full replacement JSON outside raw")
    p.add_argument("--key", help="limit scan classifications and chains to one top-level key")
    p.add_argument("--out", type=Path, help="create a fresh directory with JSON and CSV")
    args = p.parse_args(argv)
    try:
        root = args.raw.resolve()
        if args.out and args.out.resolve().is_relative_to(root):
            raise ValueError("export directory must be outside the raw dataset")
        report = preview(root, args.target, args.proposal, args.key)
        if args.out:
            export(report, args.out.resolve())
        print("TARGET", report["target"], "| KEY", repr(args.key) if args.key is not None else "(all)")
        diag = report["target_diagnostic"]
        if diag["exact_matches"] == 0:
            print("ZERO MATCH", diag["ancestor_scans"], "scans in directory scope;",
                  "mismatching entities:", json.dumps(diag["mismatch_counts"], sort_keys=True))
        for candidate in diag["index_variants"]:
            print("INDEX SPELLING", candidate["scan"], json.dumps(candidate["differences"]))
        for item in report["scans"]:
            print(item["outcome"], item["scan"], sep="\t")
            if item["outcome"] == "ambiguous":
                for group in item["groups"]:
                    if len(group) > 1:
                        print("  conflict", " | ".join(group))
            for row in item["keys"]:
                print(" ", row["key"], row["outcome"], json.dumps(row["before"], ensure_ascii=False),
                      "->", json.dumps(row["after"], ensure_ascii=False))
        print("COUNTS", json.dumps(report["counts"], sort_keys=True))
        if args.out:
            print("EXPORT", args.out)
        return 1 if "ambiguous" in report["counts"] else 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"input/output error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
