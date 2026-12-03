"""Compare an ARFF source with every cell and dictionary field in a handoff."""
import argparse
import csv
import json
from pathlib import Path
import sys
import zlib

from unfold import open_csv_file, write_tables


class TableCheck:
    def __init__(self, stream, filename):
        self.reader = csv.reader(stream, strict=True)
        self.filename = filename
        self.record = 0
        self.header = []

    def read(self):
        try:
            return next(self.reader, None)
        except (csv.Error, UnicodeError, OSError, EOFError, zlib.error) as exc:
            raise ValueError(f"{self.filename}，CSV 记录 {self.record+1}：{exc}") from exc

    def writerow(self, expected):
        cells = list(expected)
        label = "表头" if self.record == 0 else f"数据行 {self.record}"
        location = f"{self.filename}，{label}"
        actual = self.read()
        if actual is None:
            raise ValueError(f"{location}：提前结束")
        if self.record == 0:
            self.header = cells
        if len(cells) != len(actual):
            raise ValueError(f"{location}：期望 {len(cells)} 列，实得 {len(actual)} 列")
        for col, (want, got) in enumerate(zip(cells, actual)):
            if want != got:
                raise ValueError(f"{location}，列 {col+1} {self.header[col]!r}："
                                 f"期望 {want!r}，实得 {got!r}")
        self.record += 1

    def finish(self):
        if self.read() is not None:
            raise ValueError(f"{self.filename}：多余数据行 {self.record}")


def check_json(want, got, path):
    if type(want) is not type(got):
        raise ValueError(f"{path}：期望 {type(want).__name__}，实得 {type(got).__name__}")
    if isinstance(want, dict):
        if want.keys() != got.keys():
            raise ValueError(f"{path}：缺少字段 {sorted(want.keys()-got.keys())}，"
                             f"多余字段 {sorted(got.keys()-want.keys())}")
        for key, value in want.items():
            check_json(value, got[key], f"{path}.{key}")
    elif isinstance(want, list):
        if len(want) != len(got):
            raise ValueError(f"{path}：期望 {len(want)} 项，实得 {len(got)} 项")
        for i, (left, right) in enumerate(zip(want, got)):
            check_json(left, right, f"{path}[{i}]")
    elif want != got:
        raise ValueError(f"{path}：期望 {want!r}，实得 {got!r}")


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"重复字段 {key!r}")
        obj[key] = value
    return obj


def locate_table(bundle, name):
    plain = bundle/name
    packed = bundle/(name+".gz")
    if plain.exists() and packed.exists():
        raise ValueError(f"同时存在 {plain.name} 和 {packed.name}，无法确定交接版本")
    return packed if packed.exists() else plain


def verify(source_path, bundle):
    csv.field_size_limit(sys.maxsize)
    data_path = locate_table(bundle, "data.csv")
    origins_path = locate_table(bundle, "origins.csv")
    with (source_path.open(encoding="utf-8-sig") as source,
          open_csv_file(data_path, "r") as data,
          open_csv_file(origins_path, "r") as origins):
        tables = [TableCheck(data, data_path.name), TableCheck(origins, origins_path.name)]
        expected = write_tables(source, *tables)
        for table in tables:
            table.finish()
    try:
        with (bundle/"dictionary.json").open(encoding="utf-8") as stream:
            actual = json.load(stream, object_pairs_hook=unique_object)
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"dictionary.json：{exc}") from exc
    # Unfold stores levels as tuples in memory, which JSON encodes as arrays.
    for attr in expected["attributes"]:
        attr["levels"] = list(attr["levels"])
    check_json(expected, actual, "dictionary.json")
    return expected


def main():
    argp = argparse.ArgumentParser(description="只读复核原始 ARFF 和任意导出包；首个差异退出 2")
    argp.add_argument("input", type=Path)
    argp.add_argument("bundle", type=Path)
    args = argp.parse_args()
    try:
        meta = verify(args.input, args.bundle)
    except (ValueError, OSError) as exc:
        print(f"核对失败：{exc}", file=sys.stderr)
        return 2
    rows, width = meta["rows"]["total"], len(meta["attributes"])
    print(f"核对通过：{rows} 行 × {width} 列，共 {rows*width} 格的值、来源及整份字典吻合")
    return 0


if __name__ == "__main__":
    sys.exit(main())
