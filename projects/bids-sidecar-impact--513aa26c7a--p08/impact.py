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


def relocation_destination(root, target, dest):
    if dest is None or dest == target:
        return target
    if dest.is_absolute() or ".." in dest.parts or not raw_directory(dest.parent.parts):
        raise ValueError(f"destination must be a relative path inside the raw hierarchy: {dest}")
    entities(dest.name)
    if dest.name != "bold.json" and not dest.name.endswith("_bold.json"):
        raise ValueError("destination must be a BOLD JSON filename")
    folder = root / dest.parent
    if not folder.is_dir() or folder.resolve() != folder:
        raise ValueError(f"destination requires an existing regular directory: {dest.parent}")
    if os.path.lexists(root / dest):
        raise ValueError(f"destination already exists: {dest}")
    return dest


def preview(root, target, proposal, key=None, move_to=None):
    scans, sidecars = inventory(root)
    if target not in sidecars.get(target.parent, {}):
        raise ValueError(f"target must be an existing raw BOLD sidecar relative to the root: {target}")
    if proposal.resolve().is_relative_to(root):
        raise ValueError("save the proposed sidecar outside the raw dataset")
    dest = relocation_destination(root, target, move_to)
    moved = dest != target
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
        if moved:
            next_pool = {p: fields for p, fields in pool.items() if p != target}
            if dest.parent in scan.parents:
                next_pool[dest] = entities(dest.name)
            next_groups = levels(scan, next_pool)
        else:
            next_groups = groups
        after_paths = [p for group in next_groups for p in group]
        after_meta = {p: proposed if p == dest else meta[p] for p in after_paths}
        before_applies, after_applies = target in paths, dest in after_paths
        targeted = before_applies or after_applies
        conflict_before = any(len(group) > 1 for group in groups)
        conflict_after = any(len(group) > 1 for group in next_groups)
        prior = None if conflict_before else chains(groups, meta)
        later = None if conflict_after else chains(next_groups, after_meta)
        item = {"scan": scan.as_posix(), "target_applies": before_applies,
                "after_target_applies": after_applies,
                "groups": [[p.as_posix() for p in group] for group in groups],
                "after_groups": [[p.as_posix() for p in group] for group in next_groups]}
        if conflict_before or conflict_after:
            transition = "persistent" if conflict_before and conflict_after else (
                "introduced" if conflict_after else "resolved")
            item.update(outcome="ambiguous", conflict_transition=transition, keys=[])
            # A resolved side remains auditable even when a two-sided diff is impossible.
            for label, resolved in (("before", prior), ("after", later)):
                if resolved is not None:
                    item[f"{label}_resolved_chains"] = (dict(resolved) if key is None
                                                        else {key: resolved.get(key, [])})
        else:
            keys = sorted(prior.keys() | later.keys()) if key is None else [key]
            touched = edited
            if moved:
                touched = (old.keys() if before_applies else set()) | (proposed.keys() if after_applies else set())
            details = [key_result(k, prior, later, targeted, k in touched) for k in keys]
            states = {r["outcome"] for r in details}
            outcome = next((s for s in ("value_changed", "source_only", "protected") if s in states),
                           "unchanged" if targeted else "out_of_scope")
            item.update(outcome=outcome, keys=details)
        items.append(item)
    return {"format": 2, "after_target": dest.as_posix(), "target": target.as_posix(), "filter_key": key,
            "target_diagnostic": matching_diagnostic(target, scans),
            "after_target_diagnostic": matching_diagnostic(dest, scans) if moved else None,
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
                             "after_chain_json", "applicable_groups_json", "after_groups_json",
                             "conflict_transition", "before_resolved_json", "after_resolved_json"])
            for scan in report["scans"]:
                for row in scan["keys"] or [None]:
                    writer.writerow([scan["scan"], scan["outcome"],
                                     row["key"] if row else "", row["outcome"] if row else "",
                                     json.dumps(row["before"], ensure_ascii=False) if row else "",
                                     json.dumps(row["after"], ensure_ascii=False) if row else "",
                                     json.dumps(scan["groups"], ensure_ascii=False),
                                     json.dumps(scan["after_groups"], ensure_ascii=False),
                                     scan.get("conflict_transition", ""),
                                     json.dumps(scan["before_resolved_chains"], ensure_ascii=False)
                                     if "before_resolved_chains" in scan else "",
                                     json.dumps(scan["after_resolved_chains"], ensure_ascii=False)
                                     if "after_resolved_chains" in scan else ""])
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
    p.add_argument("--move-to", type=Path, help="simulate a move to a free raw BOLD JSON path")
    p.add_argument("--out", type=Path, help="create a fresh directory with JSON and CSV")
    args = p.parse_args(argv)
    try:
        root = args.raw.resolve()
        if args.out and args.out.resolve().is_relative_to(root):
            raise ValueError("export directory must be outside the raw dataset")
        report = preview(root, args.target, args.proposal, args.key, args.move_to)
        if args.out:
            export(report, args.out.resolve())
        print("TARGET", report["target"], "| KEY", repr(args.key) if args.key is not None else "(all)")
        diag = report["target_diagnostic"]
        if diag["exact_matches"] == 0:
            print("ZERO MATCH", diag["ancestor_scans"], "scans in directory scope;",
                  "mismatching entities:", json.dumps(diag["mismatch_counts"], sort_keys=True))
        for candidate in diag["index_variants"]:
            print("INDEX SPELLING", candidate["scan"], json.dumps(candidate["differences"]))
        if report["after_target_diagnostic"] is not None:
            after_diag = report["after_target_diagnostic"]
            print("MOVE TO", report["after_target"], "| exact matches before/after:",
                  diag["exact_matches"], after_diag["exact_matches"])
            for candidate in after_diag["index_variants"]:
                print("AFTER INDEX SPELLING", candidate["scan"], json.dumps(candidate["differences"]))
        for item in report["scans"]:
            print(item["outcome"], item["scan"], sep="\t")
            if item["outcome"] == "ambiguous":
                print("  conflict:", item["conflict_transition"])
                for label, groups in (("before", item["groups"]), ("after", item["after_groups"])):
                    for group in groups:
                        if len(group) > 1:
                            print("  ", label, " | ".join(group))
                    if label + "_resolved_chains" in item:
                        print("  ", label, json.dumps(item[label + "_resolved_chains"], ensure_ascii=False))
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
