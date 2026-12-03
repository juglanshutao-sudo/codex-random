"""Route one finite input event from CSV. All paths are relative to the caller."""
import argparse
import csv
import json
from decimal import Decimal, InvalidOperation
from math import isclose, isfinite
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from routing import Reach, route, row_dicts


def write_csv(path, records):
    path = Path(path)
    with NamedTemporaryFile("w", encoding="utf-8", newline="", dir=path.parent,
                            prefix=".reach-", delete=False) as stream:
        temp = Path(stream.name)
        try:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def read_event(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        table = csv.reader(f, strict=True)
        if next(table, None) != ["time_h", "in_m3_s"]:
            raise ValueError("CSV 表头应为 time_h,in_m3_s")
        times, values = [], []
        for line, cells in enumerate(table, 2):
            if len(cells) != 2:
                raise ValueError(f"第 {line} 行应有两列")
            try:
                time, inlet = Decimal(cells[0]), float(cells[1])
            except (ValueError, InvalidOperation):
                raise ValueError(f"第 {line} 行含非数值") from None
            times.append(time)
            values.append(inlet)
    if not all(t.is_finite() and isfinite(float(t)) for t in times):
        raise ValueError("时刻必须是有限数")
    if len(times) < 2 or times[0] != 0:
        raise ValueError("事件必须从 0 h 起并至少含两个采样时刻")
    dt = times[1]
    if not isfinite(dt) or dt <= 0 or any(not isclose(t - s, dt, rel_tol=1e-9)
                                            for s, t in zip(times, times[1:])):
        raise ValueError("时刻必须有限、严格递增且等间隔")
    return dt, values


def main():
    parser = argparse.ArgumentParser(description="Muskingum 单河段入流实验，打印指标 JSON，保存逐步 CSV")
    parser.add_argument("event", type=Path)
    parser.add_argument("--k", required=True, help="传播时间，小时")
    parser.add_argument("--x", required=True, help="入流权重，0 到 0.5")
    parser.add_argument("--out", type=Path, required=True, help="输出 CSV 的文件路径")
    args = parser.parse_args()
    try:
        if args.out.resolve() == args.event.resolve():
            raise ValueError("输入和输出必须使用不同的路径")
        dt, flow = read_event(args.event)
        rows, metrics = route(Reach(args.k, args.x, dt), flow)
        write_csv(args.out, row_dicts(rows))
        print(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False))
    except (OSError, csv.Error, ValueError, OverflowError, ZeroDivisionError) as exc:
        print(f"输入或演算失败：{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
