#!/usr/bin/env python3
"""Audit two labelled hierarchies as unrooted Newick trees."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

from newick import InputError, parse
from splits import candidate_pairs, crossing


def names(mask, labels):
    result = []
    while mask:
        bit = mask & -mask
        result.append(labels[bit.bit_length() - 1])
        mask ^= bit
    return result


def compare(left, right, limit=12, differences_only=False):
    left_labels = set(left.leaves)
    right_labels = set(right.leaves)
    if left_labels != right_labels:
        raise InputError(f"leaf sets differ: left only {sorted(left_labels-right_labels)!r}, "
                         f"right only {sorted(right_labels-left_labels)!r}")
    labels = sorted(left_labels)
    universe = (1 << len(labels)) - 1
    ls, lroot = left.encode(labels)
    rs, rroot = right.encode(labels)
    left_only, right_only = sorted(ls - rs), sorted(rs - ls)
    rows = {}
    for i, mask in enumerate(sorted(ls | rs), 1):
        if differences_only and mask in ls and mask in rs:
            continue
        rows[mask] = {"id": f"S{i}", "side": names(mask, labels),
                      "present": "both" if mask in ls and mask in rs else "left" if mask in ls else "right",
                      "incompatible_partners": 0}
    certificates = []
    conflicts = 0
    for lm, rm in candidate_pairs(left_only, right_only):
        witness = crossing(lm, rm, universe)
        if witness is None:
            continue
        conflicts += 1
        rows[lm]["incompatible_partners"] += 1
        rows[rm]["incompatible_partners"] += 1
        if len(certificates) < limit:
            a, b, c, d = (labels[i] for i in witness)
            certificates.append({"left_split": rows[lm]["id"], "right_split": rows[rm]["id"],
                                 "left_quartet": [[a,b],[c,d]], "right_quartet": [[a,c],[b,d]]})
    if conflicts:
        relation = "incompatible"
    elif not left_only and not right_only:
        relation = "identical"
    elif not left_only:
        relation = "right_refines_left"
    elif not right_only:
        relation = "left_refines_right"
    else:
        relation = "compatible_with_common_refinement"
    report = {
        "schema": "folio-splits/1", "mode": "unrooted-unweighted", "labels": labels,
        "left": left.stats, "right": right.stats,
        "same_root_partition": lroot == rroot,
        "relation": relation, "rf": len(left_only) + len(right_only),
        "counts": {"left": len(ls), "right": len(rs), "shared": len(ls & rs),
                   "left_only": len(left_only), "right_only": len(right_only),
                   "incompatible_pairs": conflicts},
        "splits": list(rows.values()), "witness_limit": limit, "certificates": certificates,
    }
    if differences_only:
        report["split_scope"] = "differences"
    return report


def read_bytes(path):
    return sys.stdin.buffer.read() if path == "-" else Path(path).read_bytes()


def load_inputs(paths):
    if paths.count("-") > 1:
        raise InputError("at most one input may use standard input '-'")
    trees, hashes = [], []
    for path in paths:
        raw = read_bytes(path)
        try:
            source = raw.decode("utf-8-sig")
        except UnicodeDecodeError as err:
            raise InputError(f"{path}: expected UTF-8 ({err})") from err
        trees.append(parse(source, path))
        hashes.append(hashlib.sha256(raw).hexdigest())
    return trees, hashes


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False)


def unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise InputError(f"duplicate JSON field {key!r}")
        fields[key] = value
    return fields


def verify(report, left, right, hashes):
    if not isinstance(report, dict) or report.get("schema") != "folio-splits/1":
        raise InputError("unsupported report schema")
    limit = report.get("witness_limit")
    if type(limit) is not int or limit < 0:
        raise InputError("invalid witness limit")
    if report.get("input_sha256") != hashes:
        raise InputError("input SHA-256 mismatch (left/right order and original bytes matter)")
    expected = compare(left, right, limit, differences_only=report.get("split_scope") == "differences")
    expected["input_sha256"] = hashes
    if encode(expected) != encode(report):
        raise InputError("report differs from recomputed split analysis")
    if report["certificates"]:
        graphs = [t.adjacency() for t in (left, right)]
        for cert in report["certificates"]:
            four = sum(cert["left_quartet"], [])
            for tree, graph, side in zip((left, right), graphs, ("left", "right")):
                if tree.quartet(graph, four) != cert[side + "_quartet"]:
                    raise InputError(f"{side} quartet fails independent path-distance test")


def human(report):
    counts = report["counts"]
    translations = {
        "identical": "无根拓扑相同",
        "incompatible": "存在不兼容分裂",
        "right_refines_left": "右树严格细化左树",
        "left_refines_right": "左树严格细化右树",
        "compatible_with_common_refinement": "两树各有细节，可以共同细化",
    }
    out = [translations[report["relation"]],
           f'叶 {len(report["labels"])}  ·  RF {report["rf"]}  ·  共有 {counts["shared"]}'
           f'  ·  左独有 {counts["left_only"]}  ·  右独有 {counts["right_only"]}',
           f'冲突分裂对 {counts["incompatible_pairs"]}  ·  展示四叶证书 {len(report["certificates"])}',
           "分裂的一侧列于下方，另一侧为其余全部叶。"]
    if report.get("split_scope") == "differences":
        out.append("清单仅列独有分裂，共有数量见上方。")
    statuses = {"left": "仅左", "right": "仅右", "both": "共有"}
    for row in report["splits"]:
        status = statuses[row["present"]]
        if row["present"] != "both":
            n = row["incompatible_partners"]
            status += f"，冲突对手 {n}" if n else "，可与对侧同时保留"
        out.append(f'  {row["id"]}  {status}  {encode(row["side"])}')
    for cert in report["certificates"]:
        out.append(f'  {cert["left_split"]} × {cert["right_split"]}  '
                   f'左 {encode(cert["left_quartet"])}  右 {encode(cert["right_quartet"])}')
    if not report["same_root_partition"] and report["relation"] == "identical":
        out.append("两棵树的书写根位于不同分区，全部无根分裂相同。")
    return "\n".join(out)


def write_result(result, output, inputs):
    if output in (None, "-"):
        print(result)
        return
    dest = Path(output)
    if any(dest.resolve() == Path(p).resolve() for p in inputs if p != "-"):
        raise InputError("output would overwrite an input")
    with tempfile.NamedTemporaryFile(dir=dest.parent, mode="w", encoding="utf-8", delete=False) as fh:
        tmp = Path(fh.name)
        try:
            fh.write(result + "\n")
            fh.flush()
            fh.close()
            os.replace(tmp, dest)
        finally:
            tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    cmp = sub.add_parser("compare", help="compare two trees")
    cmp.add_argument("--format", choices=("text", "json"), default="text")
    cmp.add_argument("-o", "--output", help="write atomically to this path (default stdout)")
    cmp.add_argument("--differences-only", action="store_true",
                     help="omit shared split rows; retain all counts, identifiers and certificates")
    cmp.add_argument("--witness-limit", type=int, default=12,
                     help="maximum exported certificates, all conflicts are counted (default 12)")
    chk = sub.add_parser("verify", help="audit a JSON report against the original files")
    chk.add_argument("report")
    for p in (cmp, chk):
        p.add_argument("left", help="left UTF-8 Newick file, or - for stdin")
        p.add_argument("right", help="right UTF-8 Newick file, or - for stdin")
    args = parser.parse_args()
    try:
        paths = [args.left, args.right]
        if args.action == "verify" and (paths + [args.report]).count("-") > 1:
            raise InputError("at most one input may use standard input '-'")
        trees, hashes = load_inputs(paths)
        if args.action == "verify":
            report = json.loads(read_bytes(args.report), object_pairs_hook=unique_fields)
            verify(report, *trees, hashes)
            print(f'OK  RF={report["rf"]}  certificates={len(report["certificates"])}')
        else:
            if args.witness_limit < 0:
                raise InputError("witness limit must be nonnegative")
            report = compare(*trees, args.witness_limit, differences_only=args.differences_only)
            report["input_sha256"] = hashes
            result = json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else human(report)
            write_result(result, args.output, paths)
    except (OSError, ValueError, RecursionError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
