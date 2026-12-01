"""Audit FSL diffusion sidecars against an independently supplied volume count."""
import argparse
import gzip
import json
import math
from pathlib import Path
import struct
import sys


def image_volumes(path):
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
    return dims[4] if dims[0] == 4 else 1


def read_table(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return [line.split() for line in lines if line.strip()]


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


def audit(bvals, bvecs, expected, low_b, norm_tol, shell_span):
    if expected <= 0:
        raise ValueError("volume count must be positive")
    if not all(math.isfinite(x) and x >= 0 for x in (low_b, norm_tol, shell_span)):
        raise ValueError("thresholds must be finite, nonnegative numbers")
    if norm_tol >= 0.5:
        raise ValueError("norm tolerance must be smaller than 0.5")
    issues = []
    report = {
        "expected_volumes": expected,
        "bval_row_widths": [len(r) for r in bvals],
        "bvec_row_widths": [len(r) for r in bvecs],
        "policy": {"low_b_max": low_b, "norm_tolerance": norm_tol, "shell_max_span": shell_span},
        "aligned": False, "issues": issues, "shells": [], "volumes": [],
    }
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
            value = float(token)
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
    parser.add_argument("--json", action="store_true", help="include every volume and original vector")
    args = parser.parse_args(argv)
    try:
        expected = image_volumes(args.image) if args.image else args.volumes
        report = audit(read_table(args.bval), read_table(args.bvec), expected,
                       args.low_b, args.norm_tol, args.shell_span)
    except (OSError, EOFError, ValueError) as exc:
        parser.exit(2, f"gradient-card: {exc}\n")
    print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) if args.json else human_card(report))
    return int(bool(report["issues"]))


if __name__ == "__main__":
    sys.exit(main())
