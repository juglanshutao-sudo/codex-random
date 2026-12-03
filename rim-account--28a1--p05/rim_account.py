"""按全场基数计算口沿 EVE 与克重份额，生成可回溯的陶片登记簿。"""
import argparse
import csv
import ctypes
import errno
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

COLUMNS = "batch_id context fabric form sherds weight_g rim_status rim_pct".split()
DIMENSIONS = ("context", "fabric", "form")
STATES = ("measured", "unmeasurable", "no_rim", "unrecorded")
DETAIL = ["input_line_start", "input_line", *COLUMNS, "source"]
METRICS = ["batches", "sherds", "weight_g", *[s + "_batches" for s in STATES],
           "measured_eve", "site_eve_pct", "site_weight_pct"]
NUMBER = re.compile(r"[0-9]{1,12}(?:\.[0-9]{1,6})?\Z")


def number(value, label):
    if not NUMBER.fullmatch(value):
        raise ValueError(f"{label} 需要十进制非负数（至多 12 位整数、6 位小数）")
    return Decimal(value)


def quantity(value):
    return format(value, "f").rstrip("0").rstrip(".") if "." in format(value, "f") else format(value, "f")


def share(part, whole):
    return f"{100 * part / whole:.4f}" if whole else ""


def read_rows(raw):
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, [])
    if sorted(header) not in (sorted(COLUMNS), sorted(COLUMNS + ["source"])):
        raise ValueError(f"表头须各含一次 {', '.join(COLUMNS)}，可选 source")
    rows, seen = [], set()
    start = reader.line_num + 1
    for values in reader:
        row_start, start = start, reader.line_num + 1
        if not values:
            continue
        try:
            if len(values) != len(header):
                raise ValueError("字段数量与表头不符")
            row = dict(zip(header, values))
            for key in ("batch_id", *DIMENSIONS):
                if any(unicodedata.category(c) in {"Cc", "Zl", "Zp"} for c in row[key]):
                    raise ValueError(f"{key} 只接受单行标识，不可含控制字符")
            row = {k: (v if k == "source" else v.strip()) for k, v in row.items()}
            for key in ("batch_id", *DIMENSIONS):
                if not row[key]:
                    raise ValueError(f"{key} 缺值")
            if row["batch_id"] in seen:
                raise ValueError(f"批次号重复 {row['batch_id']}")
            seen.add(row["batch_id"])
            if not re.fullmatch(r"[1-9][0-9]{0,11}", row["sherds"]):
                raise ValueError("sherds 须为正整数（至多 12 位）")
            number(row["weight_g"], "weight_g")
            state, pct = row["rim_status"], row["rim_pct"]
            if state not in STATES:
                raise ValueError(f"rim_status 应选 {', '.join(STATES)}")
            if state == "measured":
                if not pct.endswith("%"):
                    raise ValueError("已测值须显式带 %，如 25%")
                if not 0 < number(pct[:-1], "rim_pct") <= 100:
                    raise ValueError("单条观测须大于 0% 且不超过 100%，混批请拆分")
            elif pct:
                raise ValueError(f"{state} 的 rim_pct 必须留空")
            rows.append(dict(row, input_line_start=row_start, input_line=reader.line_num, source=row.get("source", "")))
        except ValueError as err:
            raise ValueError(f"CSV 第 {reader.line_num} 行：{err}") from err
    if not rows:
        raise ValueError("登记表缺少数据行")
    return rows


@dataclass
class Totals:
    sherds: int = 0
    grams: Decimal = Decimal(0)
    eve: Decimal = Decimal(0)
    states: dict = field(default_factory=lambda: dict.fromkeys(STATES, 0))

    def add(self, row):
        self.sherds += int(row["sherds"])
        self.grams += Decimal(row["weight_g"])
        state = row["rim_status"]
        self.states[state] += 1
        if state == "measured":
            self.eve += Decimal(row["rim_pct"][:-1]) / 100

    def metrics(self, site):
        known = self.states["measured"] or not (self.states["unmeasurable"] or self.states["unrecorded"])
        return dict(zip(METRICS, [
            sum(self.states.values()), self.sherds, quantity(self.grams), *self.states.values(),
            quantity(self.eve) if known else "", share(self.eve, site.eve) if known else "",
            share(self.grams, site.grams)]))


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(rows)


def publish(stage, target):
    """在一次文件系统操作中检查新名称并发布整份目录。"""
    if os.name == "nt":
        # Windows 的 os.rename 在目标存在时抛出 FileExistsError。
        stage.rename(target)
        return
    libc = ctypes.CDLL(None, use_errno=True)
    src, dst = os.fsencode(stage), os.fsencode(target)
    if sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        # AT_FDCWD, RENAME_NOREPLACE
        result = libc.renameat2(-100, src, -100, dst, 1)
    elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        # RENAME_EXCL
        result = libc.renamex_np(src, dst, 4)
    else:
        raise OSError("此平台未提供目录排他发布接口，请使用支持的平台")
    if result:
        code = ctypes.get_errno()
        if code in (errno.EEXIST, errno.ENOTEMPTY):
            raise FileExistsError(f"输出路径已存在，请另选新目录：{target}")
        raise OSError(code, os.strerror(code), target)


def report(input_path, target, dimensions, context=None, fabric=None):
    raw = input_path.read_bytes()
    rows = read_rows(raw)
    site, selection = Totals(), Totals()
    groups, contexts = defaultdict(Totals), defaultdict(Totals)
    coverage = defaultdict(Totals)
    selected = []
    for row in rows:
        site.add(row)
        if context is not None and row["context"] != context:
            continue
        if fabric is not None and row["fabric"] != fabric:
            continue
        selected.append(row)
        selection.add(row)
        group = tuple(row[k] for k in dimensions)
        groups[group].add(row)
        coverage[group, row["rim_status"]].add(row)
        contexts[row["context"]].add(row)
    if not selected:
        raise ValueError("找不到匹配批次，请核对筛选条件")
    if target.exists():
        raise ValueError(f"输出路径已存在，请另选新目录：{target}")
    summary = [f"口沿份额簿  |  {input_path.name}",
               f"全场分母  已测 EVE {site.metrics(site)['measured_eve'] or '未取得'}  ·  重量 {quantity(site.grams)} g",
               f"筛选  地层 {context or '全部'}  ·  陶质 {fabric or '全部'}",
               "地层 / 片数 / 克重 / 已测 EVE / 全场 EVE% / 全场重量% / 已测·不可测·无沿·未载（批次）"]
    for label, totals in [*sorted(contexts.items()), ("选区合计", selection)]:
        m = totals.metrics(site)
        parts = [label, str(m["sherds"]), str(m["weight_g"]), m["measured_eve"] or "—",
                 m["site_eve_pct"] or "—", m["site_weight_pct"] or "—",
                 "·".join(str(x) for x in totals.states.values())]
        summary.append(" / ".join(parts))
    message = "\n".join(summary)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "report"
        stage.mkdir()
        write_csv(stage / "groups.csv", [*dimensions, *METRICS], (
            dict(zip(dimensions, key), **g.metrics(site)) for key, g in sorted(groups.items())))
        by_status = []
        for (group, state), amounts in sorted(coverage.items()):
            metrics = amounts.metrics(site)
            by_status.append({
                **dict(zip(dimensions, group)), "rim_status": state,
                "batches": metrics["batches"], "sherds": amounts.sherds, "weight_g": metrics["weight_g"],
                "measured_eve": metrics["measured_eve"],
                "group_weight_pct": share(amounts.grams, groups[group].grams),
                "site_weight_pct": metrics["site_weight_pct"],
            })
        write_csv(stage / "coverage.csv", [*dimensions, "rim_status", "batches", "sherds", "weight_g",
                  "measured_eve", "group_weight_pct", "site_weight_pct"], by_status)
        write_csv(stage / "records.csv", DETAIL, selected)
        write_csv(stage / "unmeasurable.csv", DETAIL, (r for r in selected if r["rim_status"] == "unmeasurable"))
        write_csv(stage / "unrecorded.csv", DETAIL, (r for r in selected if r["rim_status"] == "unrecorded"))
        (stage / "report.txt").write_text(message + "\n", encoding="utf-8")
        manifest = dict(input=input_path.name, sha256=hashlib.sha256(raw).hexdigest(),
                        group_by=dimensions, context=context, fabric=fabric,
                        site=site.metrics(site), selected=selection.metrics(site))
        (stage / "scope.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        publish(stage, target)
    return message


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="UTF-8 陶片批次登记 CSV")
    parser.add_argument("--out", type=Path, required=True, help="将报表写入新目录")
    parser.add_argument("--by", default="context,fabric,form", help="分组键，用逗号连接 context、fabric、form")
    parser.add_argument("--context", help="精确筛选地层，份额仍按全场计算")
    parser.add_argument("--fabric", help="精确筛选陶质")
    args = parser.parse_args()
    dims = [s.strip() for s in args.by.split(",")]
    if not set(dims) <= set(DIMENSIONS) or len(set(dims)) != len(dims):
        parser.error("--by 仅允许不重复的 context、fabric、form")
    try:
        print(report(args.csv, args.out, dims, args.context, args.fabric))
    except (ValueError, OSError, csv.Error) as err:
        parser.exit(2, f"登记失败：{err}\n")


if __name__ == "__main__":
    main()
