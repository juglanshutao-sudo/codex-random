"""Torsion Table command line interface."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from torsion import Case, analyze, crossing, series_J
from selection import approximation_J, point, supplemental_study, tolerance_fraction

ROOT = Path(__file__).resolve().parent
PROTOCOL = ROOT/"protocol.json"


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)+"\n", encoding="utf-8")


def table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def run_case(input_path, output, tolerance_pct=5.0):
    tolerance_fraction(tolerance_pct)
    case = Case.parse(json.loads(input_path.read_text(encoding="utf-8")))
    report, u = analyze(case)
    if any(input_path.resolve() == (output/name).resolve() for name in ("solution.json", "field.csv", "selection.json")):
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
    selected = point(report["aspect_ratio"],case.torque_nm,tolerance_pct)
    selected["predictions"] = {}
    for method in selected["methods"]:
        j_mm4 = case.short**4*approximation_J(report["aspect_ratio"],method)
        stiffness = case.shear_gpa*j_mm4/case.length_mm
        selected["predictions"][method] = {
            "J_mm4":j_mm4,"stiffness_Nm_per_rad":stiffness,"twist_rad":case.torque_nm/stiffness}
    write_json(output/"selection.json", selected)
    return {**report, "selection": selected}


def run_sweep(output, tolerance_pct=5.0, selection_torque_nm=1.0):
    raw = PROTOCOL.read_bytes()
    p = json.loads(raw)
    grid = p["grid"]
    ratios = grid["aspect_ratio"]
    envelope, decisions_rows = supplemental_study(ratios,selection_torque_nm,tolerance_pct)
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
    write_json(output/"tolerance.json", envelope)
    table(output/"decisions.csv", decisions_rows)
    return {**report, "selection": envelope}


def main():
    parser = argparse.ArgumentParser(description="矩形扭转常数和近似误差实验")
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("solve", help="读取单个 JSON 截面，导出应力函数网格、J 与转角")
    one.add_argument("input", type=Path)
    one.add_argument("--out", required=True, type=Path, help="写入 case.json、solution.json、field.csv、selection.json")
    many = sub.add_parser("sweep", help="按冻结 protocol.json 扫描全部参数")
    many.add_argument("--out", required=True, type=Path)
    for command in (one, many):
        command.add_argument("--tolerance-pct", type=float, default=5.0, help="单独评估 J 和转角的百分比容差，默认 5")
    many.add_argument("--torque-nm", type=float, default=1.0, help="附加选型的扭矩，原协议始终使用 1 N·m")
    args = parser.parse_args()
    try:
        if args.command == "solve":
            result = run_case(args.input, args.out, args.tolerance_pct)
            print(f"J = {result['methods']['series']['J_mm4']:.8g} mm⁴")
            print(f"转角 = {result['methods']['series']['twist_rad']:.8g} rad")
            for method, values in result["selection"]["methods"].items():
                print(f"{method} ({args.tolerance_pct:g}%): J={values['J']['status']}, θ={values['twist']['status']}")
        else:
            result = run_sweep(args.out, args.tolerance_pct, args.torque_nm)
            print(json.dumps(result["decisions"], ensure_ascii=False))
            for method, quantities in result["selection"]["methods"].items():
                for name, finding in quantities.items():
                    intervals = finding["within_intervals"]
                    if intervals is None:
                        desc = "零扭矩，相对转角未定义"
                    elif intervals:
                        desc = " ∪ ".join(f"[{lo:.8g}, {hi:.8g}]" for lo,hi in intervals)
                    else:
                        desc = "扫描域内无满足条件的宽厚比"
                    print(f"{method} · {name} · {args.tolerance_pct:g}% 合格宽厚比 {desc}")
        print(f"已写入 {args.out}")
    except (ValueError, OSError, OverflowError) as exc:
        parser.exit(2, f"输入或输出错误：{exc}\n")


if __name__ == "__main__":
    main()
