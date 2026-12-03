"""Command-line certificate, reciprocal section CSV, and interactive workbench."""
import argparse
import csv
import json
import sys
from pathlib import Path
from model import contrast, parse_cell, reflection, section

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="晶胞消光分解台 / exact reflection workbench")
    commands = parser.add_subparsers(dest="command", required=True)
    probe = commands.add_parser("probe", help="逐项 JSON 证书")
    probe.add_argument("hkl", nargs=3, type=int)
    sweep = commands.add_parser("section", help="导出 h,k 截面 CSV")
    sweep.add_argument("--layer", type=int, default=0)
    sweep.add_argument("--radius", type=int, default=4)
    compare = commands.add_parser("contrast", help="同一 hkl 下单个点的权重扰动证书")
    compare.add_argument("hkl", nargs=3, type=int)
    compare.add_argument("--site", type=int, required=True, help="原子序号，从 1 开始")
    compare.add_argument("--weight", required=True, help="新权重，如 1/2")
    for command in (sweep, probe, compare):
        command.add_argument("--cell", type=Path, default=ROOT / "examples/diamond.json")
    args = parser.parse_args()
    try:
        cell = parse_cell(json.loads(args.cell.read_text(encoding="utf8")))
        if args.command == "probe":
            print(json.dumps(reflection(cell, args.hkl), indent=2, ensure_ascii=False))
        elif args.command == "contrast":
            print(json.dumps(contrast(cell,args.hkl,args.site,args.weight),indent=2,ensure_ascii=False))
        else:
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(["h", "k", "l", "C_re", "C_im", "B_re", "B_im", "F_re", "F_im", "I", "cause", "origin"])
            for row in section(cell, args.layer, args.radius):
                writer.writerow([*row["hkl"], *row["C"], *row["B"], *row["F"], row["intensity"], row["cause"], int(row["origin"])])
    except (ValueError, OSError) as error:
        parser.exit(2, f"输入错误 · {error}\n")


if __name__ == "__main__":
    main()
