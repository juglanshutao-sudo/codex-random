#!/usr/bin/env python3
"""Command-line entry point and certificate checker."""
import argparse
import io
import json
import sys

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from fontTools.ttLib import TTFont

from publishing import locked_parents, publish
from census import (MAX_FONT_BYTES, MAX_SCALARS, NORMALIZATIONS, ORACLE_LIMIT, RANKED_SCHEMA, SCHEMA,
                    bounded_bytes, exhaustive, get_request, label, load_faces, make_report,
                    parse_paths, valid_scalar)


def canonical(report):
    return json.dumps(report, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(",", ":")).encode("ascii")


def unique_keys(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError(f"duplicate JSON key {k!r}")
        result[k] = v
    return result


def output_json(content):
    return (json.dumps(content, indent=2, ensure_ascii=True) + "\n").encode("ascii")


def solve(args, paths):
    if bool(args.sign_key) != bool(args.signature):
        raise ValueError("use --sign-key and --signature together")
    points = get_request(args, args.normalize)
    faces = load_faces(paths, points)
    order = args.ranked_order.split(",") if args.ranked_order is not None else None
    report = make_report(faces, points, args.normalize, args.nodes, order)
    data = output_json(report)
    outputs = [(args.output, data)] if args.output else []
    if args.sign_key:
        key = serialization.load_pem_private_key(bounded_bytes(args.sign_key, 16 << 10), password=None)
        if not isinstance(key, Ed25519PrivateKey):
            raise ValueError("signing requires an unencrypted Ed25519 PEM private key")
        outputs.append((args.signature, key.sign(canonical(report))))
    inputs = [*paths.values(), args.text_file, args.repertoire, args.sign_key]
    publish(outputs, inputs, stdout_data=None if args.output else data)


def verify_independent(report, paths, faces, points):
    """Reopen selected fonts via fontTools' own preferred-map API and check evidence."""
    selected = report["selected"]
    memberships = {}
    for name in selected:
        with TTFont(io.BytesIO(bounded_bytes(paths[name], MAX_FONT_BYTES))) as font:
            cmap = font.getBestCmap() if "cmap" in font else {}
            gids = {}
            for cp in points:
                glyph = (cmap or {}).get(cp)
                if glyph is not None:
                    gid = font.getGlyphID(glyph)
                    if gid > 0:
                        gids[cp] = gid
            memberships[name] = gids
    claimed = set(points) - {int(s[2:], 16) for s in report["unresolved"]}
    actual = set().union(*(set(m) for m in memberships.values()))
    reachable = set().union(*(set(f.gids) for f in faces))
    if actual != claimed or reachable != actual:
        raise ValueError("selected coverage diverges from reachable union")
    for row in report["witnesses"]:
        cp = int(row["private_scalar"][2:], 16)
        name = row["id"]
        fresh = {k: v.get(cp, 0) for k, v in memberships.items()}
        if fresh != row["membership_gids"] or [k for k in selected if fresh[k]] != [name]:
            raise ValueError("private witness failed for " + name)
    optimization = report["optimization"]
    if len(faces) > ORACLE_LIMIT:
        return {"method": "bounded solver replay", "exhaustive_limit": ORACLE_LIMIT}
    best = exhaustive(faces, actual)
    if not optimization["lower_bound"] <= len(best) <= optimization["upper_bound"]:
        raise ValueError("claimed search bounds conflict with exhaustive enumeration")
    if optimization["status"] == "optimal" and best != selected:
        raise ValueError("claimed optimum or tie conflicts with exhaustive enumeration")
    return {"method": "exhaustive subsets", "optimal_size": len(best), "lexicographic_optimum": best}


def verify(args, paths):
    if bool(args.trusted_key) != bool(args.signature):
        raise ValueError("use --trusted-key and --signature together")
    with locked_parents([args.report, args.signature] if args.signature else [], exclusive=False):
        report = json.loads(bounded_bytes(args.report, 64 << 20), object_pairs_hook=unique_keys)
        if args.trusted_key:
            key = serialization.load_pem_public_key(bounded_bytes(args.trusted_key, 16 << 10))
            if not isinstance(key, Ed25519PublicKey):
                raise ValueError("verification requires an Ed25519 PEM public key")
            try:
                key.verify(bounded_bytes(args.signature, 1024), canonical(report))
            except InvalidSignature as exc:
                raise ValueError("signature does not match trusted key and evidence") from exc
    if not isinstance(report, dict) or report.get("schema") not in (SCHEMA, RANKED_SCHEMA):
        raise ValueError("unsupported evidence schema")
    labels = report.get("requested")
    if not isinstance(labels, list) or len(labels) > MAX_SCALARS:
        raise ValueError("invalid requested list")
    try:
        points = [int(s[2:], 16) for s in labels]
        if sorted(set(points)) != points or not all(map(valid_scalar, points)) or [label(c) for c in points] != labels:
            raise ValueError("expected sorted canonical scalar labels")
        normal = report["normalization"]
        budget = report["optimization"]["node_budget"]
    except (KeyError, TypeError, IndexError, ValueError) as exc:
        raise ValueError("invalid evidence header or requested scalars") from exc
    expected_points = get_request(args, normal)
    if expected_points is not None and expected_points != points:
        raise ValueError("supplied repertoire differs from evidence")
    faces = load_faces(paths, points)
    order = None
    if report["schema"] == RANKED_SCHEMA:
        comparison = report.get("ranked_comparison")
        if not isinstance(comparison, dict) or not isinstance(comparison.get("order"), list):
            raise ValueError("missing ranked comparison order")
        order = comparison["order"]
    if args.ranked_order is not None and args.ranked_order.split(",") != order:
        raise ValueError("supplied ranked order differs from evidence")
    expected = make_report(faces, points, normal, budget, order)
    if canonical(report) != canonical(expected):
        raise ValueError("evidence diverges from the supplied files or deterministic search replay")
    check = verify_independent(report, paths, faces, points)
    print(json.dumps({"verified": True, "signature": "trusted key verified" if args.trusted_key else "unchecked",
                      "external_repertoire_checked": expected_points is not None,
                      "reported_status": report["optimization"]["status"], "optimality_check": check}, indent=2))


def parser():
    p = argparse.ArgumentParser(description="Select the fewest local sfnt faces covering the reachable Unicode scalars.")
    commands = p.add_subparsers(dest="command", required=True)
    for name, helptext in [("solve", "build a coverage report"), ("verify", "reopen fonts and check a report")]:
        sub = commands.add_parser(name, help=helptext)
        sub.add_argument("--font", action="append", required=True, metavar="ID=PATH",
                         help="local single-face TTF/OTF candidate (repeat for every face)")
        sub.add_argument("--ranked-order", metavar="ID,ID,...",
                         help="compare (or verify) the given priority order, including all candidates once")
        inputs = sub.add_mutually_exclusive_group(required=name == "solve")
        inputs.add_argument("--text", help="literal text, including whitespace")
        inputs.add_argument("--text-file", help="UTF-8 corpus, including trailing line endings")
        inputs.add_argument("--repertoire", help="UTF-8 code-point list with U+XXXX or U+XXXX..U+YYYY tokens")
        if name == "solve":
            sub.add_argument("--normalize", choices=NORMALIZATIONS, default="literal")
            sub.add_argument("--nodes", type=int, default=100000, help="maximum search nodes (default 100000)")
            sub.add_argument("--output", help="write JSON evidence to this path (default stdout)")
            sub.add_argument("--sign-key", help="caller-controlled unencrypted Ed25519 private PEM")
            sub.add_argument("--signature", help="write detached 64-byte signature")
        else:
            sub.add_argument("report", help="saved JSON evidence")
            sub.add_argument("--trusted-key", help="independently trusted Ed25519 public PEM")
            sub.add_argument("--signature", help="read detached 64-byte signature")
    return p


def main():
    args = parser().parse_args()
    try:
        paths = parse_paths(args.font)
        if args.command == "solve":
            solve(args, paths)
        else:
            verify(args, paths)
    except (ValueError, OSError, TypeError, RecursionError) as exc:
        print(f"typecase: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
