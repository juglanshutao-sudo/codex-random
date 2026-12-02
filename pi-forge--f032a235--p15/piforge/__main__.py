import argparse
import json
import sys

from . import check_product, derive, verify
from .model import read_json


def main():
    parser = argparse.ArgumentParser(description="Exact Buckingham Pi groups and rank certificates")
    sub = parser.add_subparsers(dest="action", required=True)
    derive_cmd = sub.add_parser("derive", help="emit a JSON certificate")
    derive_cmd.add_argument("spec")
    verify_cmd = sub.add_parser("verify", help="check a certificate against its physical-variable table")
    verify_cmd.add_argument("spec")
    verify_cmd.add_argument("certificate")
    check_cmd = sub.add_parser("check", help="check a named power product and express it in the derived basis")
    check_cmd.add_argument("spec")
    check_cmd.add_argument("powers", help="JSON file mapping variable names to exponents")
    complete_cmd = sub.add_parser("complete", help="extend partial repeating variables to verified bases")
    complete_cmd.add_argument("spec")
    complete_cmd.add_argument("--given", nargs="*", help="override the spec's repeating list")
    complete_cmd.add_argument("--limit", type=int, default=12)
    for name in ("transform","verify-transform"):
        cmd = sub.add_parser(name, help="compute or verify exact basis coordinate changes")
        cmd.add_argument("spec")
        cmd.add_argument("source", help="source basis certificate")
        cmd.add_argument("target", help="target basis certificate")
        if name == "verify-transform":
            cmd.add_argument("report")
    args = parser.parse_args()
    try:
        raw = read_json(args.spec)
        if args.action == "derive":
            result = derive(raw)
        elif args.action == "complete":
            from .complete import complete
            result = complete(raw, args.given, args.limit)
        elif args.action in ("transform", "verify-transform"):
            from .transform import transform, verify_transform
            source, target = read_json(args.source), read_json(args.target)
            if args.action == "transform":
                result = transform(raw, source, target)
            else:
                result = verify_transform(raw, source, target, read_json(args.report))
        elif args.action == "verify":
            result = verify(raw, read_json(args.certificate))
        else:
            result = check_product(raw, read_json(args.powers))
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        return 0 if result.get("dimensionless", True) else 1
    except (ValueError, OSError, RecursionError) as exc:
        print(f"pi-forge: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
