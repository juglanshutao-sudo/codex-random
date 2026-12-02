"""Audit FSL diffusion sidecars against an independently supplied volume count."""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
import zlib

ASCII_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def image_info(path):
    """Read only a NIfTI-1/2 single-file header, with optional gzip compression."""
    with path.open("rb") as stream:
        if stream.peek(2)[:2] == b"\x1f\x8b":
            with gzip.GzipFile(fileobj=stream) as compressed:
                header = compressed.read(540)
        else:
            header = stream.read(540)
    for order in ("<", ">"):
        size = int.from_bytes(header[:4], "little" if order == "<" else "big")
        if size in (348, 540):
            break
    else:
        raise ValueError("unknown NIfTI header size")
    if len(header) < size:
        raise ValueError("truncated NIfTI header")
    if size == 348 and header[344:348] == b"n+1\x00":
        dims = struct.unpack_from(order + "8h", header, 40)
    elif size == 540 and header[4:12] == b"n+2\x00\r\n\x1a\n":
        dims = struct.unpack_from(order + "8q", header, 16)
    else:
        raise ValueError("expected a single-file NIfTI-1 or NIfTI-2 image")
    if dims[0] not in (3, 4) or min(dims[1:dims[0] + 1]) < 1:
        raise ValueError("expected a nonempty 3D or 4D NIfTI")
    return {
        "kind": "nifti_header", "path": str(path), "dimensions": list(dims[1:dims[0] + 1]),
        "volumes": dims[4] if dims[0] == 4 else 1,
        "header_sha256": hashlib.sha256(header[:size]).hexdigest(),
    }


def image_volumes(path):
    return image_info(path)["volumes"]


def read_source(path):
    data = path.read_bytes()
    rows = [line.split() for line in data.decode("utf-8-sig").splitlines() if line.strip()]
    return rows, {"path": str(path), "sha256": hashlib.sha256(data).hexdigest()}


def read_table(path):
    return read_source(path)[0]


def classify_shells(volumes, low_b, span):
    """Partition sorted b-values by a bound on each positive shell's full range."""
    known = sorted((v["b"], v["volume"]) for v in volumes if v["b"] is not None)
    shells = []
    for bval, volume in known:
        key = "low-b" if bval <= low_b else "weighted"
        if (not shells or shells[-1]["kind"] != key or
                (key == "weighted" and bval - shells[-1]["min_b"] > span)):
            shells.append({"kind": key, "min_b": bval, "max_b": bval, "volumes": []})
        shell = shells[-1]
        shell["max_b"] = bval
        shell["volumes"].append(volume)
    for shell in shells:
        shell["volumes"].sort()
        shell["count"] = len(shell["volumes"])
    return shells


def match_targets(volumes, targets, tolerance, low_b, issues):
    members = {target: [] for target in sorted(targets)}
    for volume in volumes:
        b = volume["b"]
        if b is None or b <= low_b:
            continue
        candidates = [t for t in members if abs(t - b) <= tolerance]
        if len(candidates) == 1:
            members[candidates[0]].append(volume["volume"])
        else:
            code = "ambiguous_target" if candidates else "outside_targets"
            issues.append({"code": code, "volume": volume["volume"], "b": b, "candidates": candidates})
    result = []
    for target, indices in members.items():
        if not indices:
            issues.append({"code": "target_without_unique_match", "target": target})
        result.append({"target": target, "count": len(indices), "volumes": indices})
    return result


def audit(bvals, bvecs, expected, low_b, norm_tol, shell_span, targets=(), target_tol=None):
    if expected <= 0:
        raise ValueError("volume count must be positive")
    if not all(math.isfinite(x) and x >= 0 for x in (low_b, norm_tol, shell_span)):
        raise ValueError("thresholds must be finite, nonnegative numbers")
    if norm_tol >= 0.5:
        raise ValueError("norm tolerance must be smaller than 0.5")
    if target_tol is not None and not targets:
        raise ValueError("target tolerance requires at least one target")
    if target_tol is None:
        target_tol = 50.0
    if not math.isfinite(target_tol) or target_tol < 0:
        raise ValueError("target tolerance must be finite and nonnegative")
    if len(set(targets)) != len(targets) or any(not math.isfinite(t) or t <= low_b for t in targets):
        raise ValueError("targets must be distinct finite b-values above the low-b ceiling")
    issues = []
    report = {
        "expected_volumes": expected,
        "bval_row_widths": [len(r) for r in bvals],
        "bvec_row_widths": [len(r) for r in bvecs],
        "policy": {"low_b_max": low_b, "norm_tolerance": norm_tol, "shell_max_span": shell_span},
        "aligned": False, "issues": issues, "shells": [], "volumes": [],
    }
    if targets:
        report["policy"].update(targets=sorted(targets), target_tolerance=target_tol)
        report["target_matches"] = None
    for table, rows, required in (("bval", bvals, 1), ("bvec", bvecs, 3)):
        if len(rows) != required:
            issues.append({"code": "row_count", "table": table, "expected": required, "found": len(rows)})
        for index, row in enumerate(rows, 1):
            if len(row) != expected:
                issues.append({"code": "column_count", "table": table, "row": index,
                               "expected": expected, "found": len(row)})
    if issues:
        return report
    report["aligned"] = True

    def number(token, field, volume):
        try:
            value = float(token) if ASCII_NUMBER.fullmatch(token) else math.nan
        except ValueError:
            value = math.nan
        if not math.isfinite(value):
            issues.append({"code": "invalid_number", "volume": volume, "field": field, "token": token})
            return None
        return value

    for volume, (b_token, *coordinates) in enumerate(zip(bvals[0], *bvecs), 1):
        b = number(b_token, "b", volume)
        if b is not None and b < 0:
            issues.append({"code": "negative_b", "volume": volume, "value": b})
            b = None
        vector = [number(token, axis, volume) for axis, token in zip("xyz", coordinates)]
        norm = None
        if None not in vector:
            norm = math.hypot(*vector)
            if not math.isfinite(norm):
                issues.append({"code": "norm_overflow", "volume": volume})
                norm = None
        if b is not None and norm is not None:
            is_unit = 1 - norm_tol <= norm <= 1 + norm_tol
            if b <= low_b and not (norm <= norm_tol or is_unit):
                issues.append({"code": "low_b_vector", "volume": volume, "norm": norm})
            if b > low_b and not is_unit:
                issues.append({"code": "weighted_vector", "volume": volume, "norm": norm})
        report["volumes"].append({"volume": volume, "b": b, "vector": vector, "norm": norm})
    report["shells"] = classify_shells(report["volumes"], low_b, shell_span)
    if targets:
        report["target_matches"] = match_targets(report["volumes"], targets, target_tol, low_b, issues)
    return report


def human_card(result):
    state = "REVIEW" if result["issues"] else "PASS"
    lines = [f"{state} | {result['expected_volumes']} expected volumes",
             f"bval widths {result['bval_row_widths']} | bvec widths {result['bvec_row_widths']}"]
    for issue in result["issues"]:
        details = " ".join(f"{k}={v}" for k, v in issue.items() if k != "code")
        lines.append(f"! {issue['code']} {details}")
    if not result["aligned"]:
        lines.append("Volume assignment withheld until row and column counts agree.")
    for shell in result["shells"]:
        members = ",".join(str(n) for n in shell["volumes"])
        lines.append(f"{shell['kind']} {shell['min_b']:g}..{shell['max_b']:g} s/mm²"
                     f" | {shell['count']} volumes | 1-based {members}")
    for match in result.get("target_matches") or []:
        lines.append(f"target {match['target']:g} s/mm² | {match['count']} unique"
                     f" | 1-based {','.join(str(n) for n in match['volumes']) or '—'}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bval", type=Path)
    parser.add_argument("bvec", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--volumes", type=int, help="independent acquisition volume count")
    group.add_argument("--image", type=Path, help="NIfTI-1/2 single-file image (.nii or .nii.gz)")
    parser.add_argument("--low-b", type=float, default=50, help="inclusive low-b ceiling, s/mm²")
    parser.add_argument("--norm-tol", type=float, default=0.01, help="absolute vector norm tolerance")
    parser.add_argument("--shell-span", type=float, default=100, help="maximum b range in a weighted group")
    parser.add_argument("--targets", type=float, nargs="+", help="nominal weighted b-values in the protocol")
    parser.add_argument("--target-tol", type=float, help="absolute nominal matching tolerance, default 50 s/mm²")
    parser.add_argument("--json", action="store_true", help="include every volume and original vector")
    args = parser.parse_args(argv)
    try:
        count = image_info(args.image) if args.image else {"kind": "declared", "volumes": args.volumes}
        bvals, bval_info = read_source(args.bval)
        bvecs, bvec_info = read_source(args.bvec)
        report = audit(bvals, bvecs, count["volumes"], args.low_b, args.norm_tol, args.shell_span,
                       args.targets or (), args.target_tol)
        report["sources"] = {"bval": bval_info, "bvec": bvec_info, "count": count}
    except (OSError, EOFError, ValueError, zlib.error) as exc:
        parser.exit(2, f"gradient-card: {exc}\n")
    print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) if args.json else human_card(report))
    return int(bool(report["issues"]))


if __name__ == "__main__":
    sys.exit(main())
