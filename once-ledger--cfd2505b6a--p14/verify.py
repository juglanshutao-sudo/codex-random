"""独立入口。此文件及依赖不导入搜索器或主程序。"""
import argparse
import sys
from files import read_cert, read_problem
from kernel import replay


def main():
    parser = argparse.ArgumentParser(description="只交一次 · 根据原声明独立重验证书")
    parser.add_argument("source")
    parser.add_argument("certificate")
    args = parser.parse_args()
    try:
        cert = replay(read_problem(args.source), read_cert(args.certificate))
        print("VERIFIED", cert["kind"], cert["statement"])
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        print("REJECTED", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
