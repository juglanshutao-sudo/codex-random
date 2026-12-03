"""从同层读龄子样本抬升到总体体长频数。仅使用 Python 标准库。"""
import argparse
from collections import defaultdict
import csv
import ctypes
import errno
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
import os
import shutil
import sys
import tempfile


def records(path, reader):
    while True:
        first = reader.line_num + 1
        try:
            cells = next(reader)
        except StopIteration:
            return
        except csv.Error as error:
            last = max(first, reader.line_num)
            lines = str(first) if first == last else f"{first}–{last}"
            raise ValueError(f"{path} 第 {lines} 行 CSV 格式错误（{error}）") from error
        yield cells, f"{path} 第 {first} 行"


def read_rows(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = records(path, csv.reader(handle, strict=True))
        if next(rows, ([], ""))[0] != fields:
            raise ValueError(f"{path} 第 1 行表头须为 {','.join(fields)}")
        for cells, where in rows:
            if not cells:
                continue
            cells = [cell.strip() for cell in cells]
            if len(cells) != len(fields) or not all(cells):
                raise ValueError(f"{where} 缺列、空值或列数不符")
            yield cells, where


def integer(value, where):
    if not (value.isascii() and value.isdecimal()):
        raise ValueError(f"{where} 需要非负整数，收到 {value!r}")
    return int(value)


def load_inputs(lengths, ages):
    sizes = {}
    for (layer, band, value), where in read_rows(lengths, ["stratum", "length_bin", "total"]):
        key = layer, band
        if key in sizes:
            raise ValueError(f"{where} 重复体长档 {key}")
        sizes[key] = integer(value, where)
    if not sizes:
        raise ValueError("长度频数为空")
    readings = defaultdict(dict)
    for (layer, band, label, value), where in read_rows(ages, ["stratum", "length_bin", "age", "read_count"]):
        key = layer, band
        age = integer(label, where)
        if key not in sizes:
            raise ValueError(f"{where} 读龄档 {key} 缺少长度频数")
        if age in readings[key]:
            raise ValueError(f"{where} 重复读龄键 {(*key, age)}")
        readings[key][age] = integer(value, where)
    for key, counts in readings.items():
        if sum(counts.values()) > sizes[key]:
            raise ValueError(f"{key} 读龄尾数超过总体 {sizes[key]}")
    return sizes, readings


def number(value):
    if value is None:
        return ""
    with localcontext() as context:
        context.prec = 16
        return str(Decimal(value.numerator) / Decimal(value.denominator))


def estimate(sizes, readings):
    inventory = defaultdict(list)
    for (layer, band), size in sizes.items():
        inventory[layer].append((band, size))
    key_rows, bin_rows, age_rows, mass_rows = [], [], [], []
    for layer, bins in sorted(inventory.items()):
        ages = sorted({age for band, _ in bins for age in readings.get((layer, band), {})})
        raised = {age: Fraction(0) for age in ages}
        total = covered = read = 0
        for band, size in sorted(bins):
            counts = readings.get((layer, band), {})
            n = sum(counts.values())
            total += size
            read += n
            if n:
                covered += size
                for age in ages:
                    count = counts.get(age, 0)
                    probability = Fraction(count, n)
                    expected = size * probability
                    raised[age] += expected
                    key_rows.append((layer, band, age, count, n, number(probability),
                                     size, str(expected), number(expected)))
            status = "covered" if n else ("unaged" if size else "empty")
            bin_rows.append((layer, band, size, n, size if n else 0, 0 if n else size, status))
        if sum(raised.values()) != covered:
            raise ArithmeticError(f"{layer} 各龄合计不符")
        for age, expected in raised.items():
            conditional = expected / covered if covered else None
            all_share = expected / total if total else None
            age_rows.append((layer, age, str(expected), number(expected), covered,
                             number(conditional), total, number(all_share)))
        mass_rows.append((layer, total, read, covered, total - covered,
                          number(Fraction(covered, total)) if total else ""))
    return {
        "key.csv": (["stratum","length_bin","age","read_count","read_total","p_age_given_bin",
                     "total","expected_exact","expected_count"], key_rows),
        "bins.csv": (["stratum","length_bin","total","read_total","assigned","unassigned","status"], bin_rows),
        "ages.csv": (["stratum","age","expected_exact","expected_count","covered_total",
                     "prop_among_covered","total","assigned_share_of_total"], age_rows),
        "balance.csv": (["stratum","total","read_total","assigned","unassigned","coverage"], mass_rows),
    }


def publish_new_directory(stage, out):
    """Submit one exclusive rename. Several POSIX renames can replace empty dirs."""
    if os.name == "nt":
        # Windows os.rename already fails when the destination exists.
        os.rename(stage, out)
        return
    source, target = os.fsencode(stage), os.fsencode(out)
    libc = ctypes.CDLL(None, use_errno=True)
    if sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        rename = libc.renameat2
        rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                           ctypes.c_char_p, ctypes.c_uint]
        at_fdcwd, rename_noreplace = -100, 1
        arguments = (at_fdcwd, source, at_fdcwd, target, rename_noreplace)
    elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        rename = libc.renamex_np
        rename.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
        rename_excl = 0x4
        arguments = (source, target, rename_excl)
    else:
        raise OSError(errno.ENOTSUP, "当前系统未提供排他目录重命名", out)
    rename.restype = ctypes.c_int
    if rename(*arguments) != 0:
        error = ctypes.get_errno()
        if error in (errno.EEXIST, errno.ENOTEMPTY):
            raise FileExistsError(error, "输出目录已存在，请指定新目录", out)
        raise OSError(error, os.strerror(error), out)


def publish(tables, out):
    if out.exists():
        raise ValueError(f"输出目录已存在，请指定新目录：{out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(dir=out.parent))
    try:
        for name, (columns, rows) in tables.items():
            with (stage / name).open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle, lineterminator="\n")
                writer.writerow(columns)
                writer.writerows(rows)
        publish_new_directory(stage, out)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lengths", type=Path, help="总体长度频数 CSV")
    parser.add_argument("ages", type=Path, help="同层读龄计数 CSV")
    parser.add_argument("out", type=Path, help="新建的结果目录")
    args = parser.parse_args()
    try:
        tables = estimate(*load_inputs(args.lengths, args.ages))
        publish(tables, args.out)
        for layer, total, read, assigned, unknown, _ in tables["balance.csv"][1]:
            print(f"{layer}：总体 {total} 尾，已读 {read} 尾，已分配 {assigned} 尾，待补读档含 {unknown} 尾")
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(2, f"输入或输出错误：{error}\n")


if __name__ == "__main__":
    main()
