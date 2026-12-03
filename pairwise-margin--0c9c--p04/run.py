import argparse
import json
import sys
from pathlib import Path
from margin import audit, read_case, scores


def main():
    parser = argparse.ArgumentParser(description="Sharp classifier agreement bounds from marginal counts")
    parser.add_argument("input",type=Path)
    parser.add_argument("--audit",action="store_true",help="rank single-cell audits by worst residual width")
    args = parser.parse_args()
    try:
        case = read_case(json.loads(args.input.read_text(encoding="utf-8")))
        result = scores(case)
        if args.audit:
            result["audit"] = audit(case)
        print(json.dumps(result,indent=2,ensure_ascii=False))
    except (ValueError,OSError) as exc:
        print(f"error: {exc}",file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
