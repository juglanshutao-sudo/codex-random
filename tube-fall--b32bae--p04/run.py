"""Recompute one literature geometry or a user's timing worksheet."""
import argparse
import json
from falling_ball import compare, literature, load_measurement


def main():
    parser = argparse.ArgumentParser(description="管中落球｜已发表数据与定长计时")
    sub = parser.add_subparsers(dest="mode", required=True)
    p = sub.add_parser("row", help="按表内 λ 选择已发表条件，也可提供自测 k")
    p.add_argument("ratio", type=float, help="球径 / 管内径")
    p.add_argument("--k", type=float, help="自测阻力放大倍数")
    p.add_argument("--uk", type=float, help="k 的绝对半宽")
    p.add_argument("--ur", type=float, help="直径比的绝对半宽")
    m = sub.add_parser("measure", help="计算定长计时 JSON")
    m.add_argument("file")
    args = parser.parse_args()
    try:
        if args.mode == "measure":
            result = load_measurement(args.file)
        elif args.k is None and args.uk is None and args.ur is None:
            rows = [a for a in literature() if a["lambda"] == args.ratio]
            if not rows:
                raise ValueError("请选择表中直径比；自测条件需同时给 --k、--uk、--ur")
            result = rows[0]
        else:
            if None in (args.k, args.uk, args.ur):
                raise ValueError("自测条件需同时给 --k、--uk、--ur，零半宽只表示固定输入")
            result = compare(args.ratio, args.k, args.uk, args.ur)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    except (ValueError, OSError, ArithmeticError) as error:
        parser.exit(2, f"输入错误：{error}\n")


if __name__ == "__main__":
    main()
