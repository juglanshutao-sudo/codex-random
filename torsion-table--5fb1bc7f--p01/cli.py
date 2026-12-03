"""Torsion Table command line interface."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from torsion import Case, analyze, crossing, series_J

ROOT = Path(__file__).resolve().parent
PROTOCOL = ROOT/"protocol.json"


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)+"\n", encoding="utf-8")


def table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def run_case(input_path, output):
    case = Case.parse(json.loads(input_path.read_text(encoding="utf-8")))
    report, u = analyze(case)
    if any(input_path.resolve() == (output/name).resolve() for name in ("solution.json", "field.csv")):
        raise ValueError("输出文件与输入重名；请指定其他 --out 目录")
    output.mkdir(parents=True, exist_ok=True)
    if input_path.resolve() != (output/"case.json").resolve():
        write_json(output/"case.json", report["case"])
    write_json(output/"solution.json", report)
    with (output/"field.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["x_mm","y_mm","prandtl_phi_mm2"])
        for row in range(case.ny+1):
            for col in range(case.nx+1):
                writer.writerow([col*case.side_x_mm/case.nx, row*case.side_y_mm/case.ny, u[row, col]])
    return report


def run_sweep(output):
    raw = PROTOCOL.read_bytes()
    p = json.loads(raw)
    grid = p["grid"]
    ratios = grid["aspect_ratio"]
    intervals = grid["short_side_intervals"]
    terms = p["reference"]["terms"]
    thin, polar, fine, rows = {}, {}, {}, []
    for ratio in ratios:
        for n in intervals:
            case = Case.parse(dict(side_x_mm=ratio*grid["short_mm"], side_y_mm=grid["short_mm"],
                                   intervals_short=n,length_mm=grid["length_mm"],
                                   shear_gpa=grid["shear_gpa"], torque_nm=grid["torque_nm"]))
            report, _ = analyze(case, terms)
            for method, fields in report["methods"].items():
                rows.append({"aspect_ratio": ratio,"short_intervals": n,"x_intervals": case.nx,
                             "y_intervals": case.ny,"method": method,**fields,
                             "fd_relative_residual_inf": report["discrete_relative_residual_inf"],
                             "series_tail_bound_mm4": report["series_tail_bound_mm4"]})
            methods = report["methods"]
            thin[ratio] = methods["thin_strip"]["J_relative_error"]
            polar[ratio] = methods["polar_area_moment"]["J_relative_error"]
            if n == 64:
                fine[ratio] = methods["finite_difference"]["J_relative_error"]
    h1_fail = [{"current": b, "previous": a, "reason": "nondecreasing"}
               for a,b in zip(ratios,ratios[1:]) if thin[a] <= thin[b]]
    if thin[10] <= 0.05:
        h1_fail.append({"ratio": 10, "reason": "error at or below 5%"})
    if thin[20] >= 0.05:
        h1_fail.append({"ratio": 20, "reason": "error at or above 5%"})
    h2_fail = [r for r in ratios if polar[r] < 0.15]
    q1_fail = [r for r in ratios if abs(fine[r]) >= 0.002]
    brackets = crossing(ratios, lambda r: (r/3)/series_J(r,1,terms)[0]-1, 0.05, 1e-7)
    decisions = {key: {"supported_on_grid": not failures, "exceptions": failures}
                 for key, failures in [("H1", h1_fail), ("H2", h2_fail), ("Q1", q1_fail)]}
    report = {"protocol_sha256": hashlib.sha256(raw).hexdigest(), "cases": len(ratios)*len(intervals),
              "rows": len(rows), "decisions": decisions, "thin_J_error_at_10": thin[10],
              "thin_J_error_at_20": thin[20], "smallest_polar_J_error": min(polar.values()),
              "worst_fine_absolute_J_error": max(map(abs,fine.values())),
              "worst_fine_ratio": max(fine, key=lambda r:abs(fine[r])),
              "threshold_5pct_status": {0:"unbracketed",1:"single"}.get(len(brackets),"multiple"),
              "threshold_5pct_brackets": brackets}
    output.mkdir(parents=True, exist_ok=True)
    table(output/"raw.csv", rows)
    write_json(output/"summary.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description="矩形扭转常数和近似误差实验")
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("solve", help="读取单个 JSON 截面，导出应力函数网格、J 与转角")
    one.add_argument("input", type=Path)
    one.add_argument("--out", required=True, type=Path, help="写入 case.json、solution.json、field.csv")
    many = sub.add_parser("sweep", help="按冻结 protocol.json 扫描全部参数")
    many.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "solve":
            result = run_case(args.input, args.out)
            print(f"J = {result['methods']['series']['J_mm4']:.8g} mm⁴")
            print(f"转角 = {result['methods']['series']['twist_rad']:.8g} rad")
        else:
            result = run_sweep(args.out)
            print(json.dumps(result["decisions"], ensure_ascii=False))
        print(f"已写入 {args.out}")
    except (ValueError, OSError, OverflowError) as exc:
        parser.exit(2, f"输入或输出错误：{exc}\n")


if __name__ == "__main__":
    main()
