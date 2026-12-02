"""JSON command line interface for comparing ordered point sequences."""
import argparse
import json
import sys
from frechet import certificate, decide, describe, exact, greedy


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("输入应为包含 a、b、threshold_sq 的 JSON 对象")
    for key in ("a", "b"):
        curve = data.get(key)
        if not isinstance(curve, list) or not curve:
            raise ValueError(f"{key} 应为非空点序列")
        for index, point in enumerate(curve):
            if (not isinstance(point, list) or len(point) != 2
                    or any(type(value) is not int for value in point)):
                raise ValueError(f"{key}[{index}] 应为两个整数的数组")
    threshold = data.get("threshold_sq")
    if type(threshold) is not int or threshold < 0:
        raise ValueError("threshold_sq 应为非负整数（平方距离）")
    return data["a"], data["b"], threshold


def analyze(data, mode, witness):
    a, b, threshold = validate(data)
    reachable, cells, dead = decide(a, b, threshold)
    result = dict(threshold_sq=threshold, reachable=reachable, first_dead_row=dead,
                  visited_cells=cells, total_cells=len(a) * len(b))
    if mode == "compare":
        optimum = exact(a, b)
        result["exact_sq"] = optimum
        result["greedy"] = describe(a, b, greedy(a, b))
        if witness:
            result["certificate"] = describe(a, b, certificate(a, b, optimum))
            result["certificate_scan_cells"] = len(a) * len(b)
    return result


def main():
    parser = argparse.ArgumentParser(description="比较两条有序二维整数轨迹的离散 Fréchet 平方距离")
    parser.add_argument("file", nargs="?", default="-", help="输入 JSON 文件，- 或省略时取标准输入")
    parser.add_argument("--mode", choices=["compare", "decide"], default="compare",
                        help="compare 同时求精确值和贪心路径，decide 只做阈值判定")
    parser.add_argument("--certificate", action="store_true", help="重建精确最优配对（compare 模式）")
    args = parser.parse_args()
    if args.certificate and args.mode != "compare":
        parser.error("--certificate 需配合 --mode compare")
    try:
        if args.file == "-":
            data = json.load(sys.stdin)
        else:
            with open(args.file, encoding="utf-8") as handle:
                data = json.load(handle)
        result = analyze(data, args.mode, args.certificate)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as error:
        parser.exit(2, f"输入错误：{error}\n")


if __name__ == "__main__":
    main()
