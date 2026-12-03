"""BOLD sidecar filename matching and top-down inheritance."""

import re
from collections import defaultdict


def entities(name):
    """Parse the entity prefix of a raw BOLD filename."""
    stem = re.fullmatch(r"(.+)\.nii(?:\.gz)?|(.+)\.json", name)
    if not stem:
        raise ValueError(f"Unsupported filename: {name}")
    parts = (stem[1] or stem[2]).split("_")
    if parts.pop() != "bold":
        raise ValueError(f"Not a BOLD filename: {name}")
    result = {}
    for field in parts:
        match = re.fullmatch(r"([a-zA-Z0-9]+)-([a-zA-Z0-9+]+)", field)
        if not match or match[1] in result:
            raise ValueError(f"Invalid or repeated entity in {name}: {field}")
        result[match[1]] = match[2]
    return result


def levels(scan, sidecars):
    """Group applicable files by directory, retaining ties as evidence."""
    fields = entities(scan.name)
    by_dir = defaultdict(list)
    for path, required in sidecars.items():
        if path.parent in scan.parents and required.items() <= fields.items():
            by_dir[path.parent].append(path)
    return [sorted(by_dir[d]) for d in reversed(scan.parents) if d in by_dir]


def chains(groups, metadata):
    """A conflict is a property of the candidate set, even for disjoint keys."""
    if any(len(group) > 1 for group in groups):
        raise ValueError("Ambiguous same-directory metadata")
    traces = defaultdict(list)
    for group in groups:
        path, = group
        for key, value in metadata[path].items():
            traces[key].append({"source": path.as_posix(), "value": value})
    return traces


def matching_diagnostic(target, scans):
    """Recognize index spelling differences without treating labels as integers."""
    wanted = entities(target.name)
    ancestor_scans = exact = 0
    variants, mismatch_counts = [], defaultdict(int)
    for scan in scans:
        if target.parent not in scan.parents:
            continue
        ancestor_scans += 1
        actual = entities(scan.name)
        differences = [{"entity": k, "target": v, "scan": actual.get(k)}
                       for k, v in wanted.items() if actual.get(k) != v]
        if not differences:
            exact += 1
            continue
        for diff in differences:
            mismatch_counts[diff["entity"]] += 1
        # Leading zeros are a possible orthographic variant only on BOLD indices.
        if all(d["entity"] in {"run", "echo"} and d["target"].isascii() and d["target"].isdigit()
               and d["scan"] and d["scan"].isascii() and d["scan"].isdigit()
               and d["target"].lstrip("0") == d["scan"].lstrip("0") for d in differences):
            variants.append({"scan": scan.as_posix(), "differences": differences})
    return {"exact_matches": exact, "ancestor_scans": ancestor_scans,
            "outside_directory": len(scans) - ancestor_scans,
            "mismatch_counts": dict(mismatch_counts), "index_variants": variants}
