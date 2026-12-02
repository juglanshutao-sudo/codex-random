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
