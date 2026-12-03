"""将原表分区面积/流量与 SI 测流簿的全精度复算逐行比较。"""
import argparse
import csv
from decimal import Decimal as D
import io
from pathlib import Path
import sys

from gauging import compute, csv_records, number, plain

FORMATS = {
    ("vertical_id", "area_ft2", "discharge_ft3_s"): (D(".3048"), "ft2", "ft3_s"),
    ("vertical_id", "area_m2", "discharge_m3_s"): (D(1), "m2", "m3_s"),
}


def compare(book_data, ref_data):
    panels, _ = compute(book_data)
    refs = csv_records(csv.reader(io.StringIO(ref_data.decode("utf-8-sig"), newline=""), strict=True))
    fields = tuple(next(refs, (0, []))[1])
    if fields not in FORMATS:
        raise ValueError("对照表需要 vertical_id 及同单位的 area_ft2,discharge_ft3_s 或 area_m2,discharge_m3_s")
    factor, area_unit, flow_unit = FORMATS[fields]
    indexed = {}
    for line, cells in refs:
        if len(cells) != 3:
            raise ValueError(f"对照表第 {line} 行应有三列")
        record = dict(zip(fields, (cell.strip() for cell in cells)))
        label = record["vertical_id"]
        if label in indexed or not label:
            raise ValueError(f"对照表第 {line} 行垂线号重复或缺失")
        try:
            area, flow = (number(record, field) for field in fields[1:])
            if area < 0:
                raise ValueError("面积应非负")
        except ValueError as exc:
            raise ValueError(f"对照表第 {line} 行：{exc}") from exc
        indexed[label] = (line, area, flow)
    expected = {p["vertical_id"] for p in panels}
    if expected != indexed.keys():
        raise ValueError(f"垂线号无法一一配对，缺少 {sorted(expected - indexed.keys())}，多出 {sorted(indexed.keys() - expected)}")

    header = ["vertical_id","book_line","reference_line",f"computed_{area_unit}", f"reference_{area_unit}",
              f"delta_{area_unit}", f"computed_{flow_unit}", f"reference_{flow_unit}", f"delta_{flow_unit}"]
    rows, deviations = [], []
    total_calc = total_ref = D(0)
    for panel in panels:
        label = panel["vertical_id"]
        ref_line, ref_area, ref_flow = indexed[label]
        area = D(panel["area_m2"]) / factor ** 2
        flow = D(panel["discharge_m3_s"]) / factor ** 3
        delta = flow - ref_flow
        values = [area, ref_area, area - ref_area, flow, ref_flow, delta]
        rows.append([label, panel["line"], ref_line] + [plain(v.quantize(D(".00000001"))) for v in values])
        deviations.append((abs(delta), label))
        total_calc += flow
        total_ref += ref_flow
    max_delta = max(d for d, _ in deviations)
    worst = "、".join(label for d, label in deviations if d == max_delta) if max_delta else "全部一致"
    unit = "ft³/s" if factor != 1 else "m³/s"
    status = (f"复算 {total_calc:.6f}，原表 {total_ref:.6f}，差额 {total_calc-total_ref:+.6f} {unit}。"
              f"最大分区绝对差 {max_delta:.6f} {unit}，回查 {worst}。")
    return header, rows, status


def main():
    parser = argparse.ArgumentParser(description="按垂线号对照纸表的部分面积与流量。CSV 写入标准输出，摘要写入标准错误。")
    parser.add_argument("book", type=Path, help="自然水边 SI 测流簿")
    parser.add_argument("reference", type=Path, help="原表部分面积及流量（英制或 SI）")
    args = parser.parse_args()
    try:
        header, rows, status = compare(args.book.read_bytes(), args.reference.read_bytes())
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
        print(status, file=sys.stderr)
    except (ValueError, OSError) as error:
        parser.exit(2, f"对照失败：{error}\n")


if __name__ == "__main__":
    main()
