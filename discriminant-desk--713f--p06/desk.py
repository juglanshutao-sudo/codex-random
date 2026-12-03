"""Command line for Discriminant Desk."""
import argparse
import json
import sys

from certificate import load_certificate, verify
from forms import classes, discriminant, reduce_form


def main():
    parser = argparse.ArgumentParser(description="二元正定整型的真等价约化与本原类枚举")
    commands = parser.add_subparsers(dest="command", required=True)
    reduce = commands.add_parser("reduce", help="约化 ax²+bxy+cy² 并签出矩阵证书")
    reduce.add_argument("form", metavar="系数", type=int, nargs=3)
    enum = commands.add_parser("classes", help="枚举负判别式的全部本原类")
    enum.add_argument("D", type=int)
    check = commands.add_parser("verify", help="独立验算 JSON 证书")
    check.add_argument("file", help="文件路径或 -（标准输入）")
    args = parser.parse_args()
    try:
        if args.command == "reduce":
            reduced, matrix = reduce_form(args.form)
            result = dict(format="discriminant-desk/1", original=args.form, reduced=reduced,
                          matrix=matrix, discriminant=discriminant(args.form))
        elif args.command == "classes":
            forms = classes(args.D)
            result = dict(discriminant=args.D, class_number=len(forms), classes=forms)
        else:
            if args.file == "-":
                doc = load_certificate(sys.stdin)
            else:
                with open(args.file, encoding="utf-8") as source:
                    doc = load_certificate(source)
            verify(doc)
            result = dict(valid=True, discriminant=doc["discriminant"], reduced=doc["reduced"])
        print(json.dumps(result, ensure_ascii=False))
    except (ValueError, OSError) as error:
        parser.exit(2, f"错误：{error}\n")


if __name__ == "__main__":
    main()
