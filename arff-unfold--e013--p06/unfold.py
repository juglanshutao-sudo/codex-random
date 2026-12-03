"""Stream dense and sparse ARFF into a CSV table and its provenance ledger."""
import argparse
import csv
import gzip
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")
INDEX = re.compile(r"[0-9]+\Z")
WORD = re.compile(r"""[^\s,{}'"%]+""")
ESCAPES = {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f",
           '"': '"', "'": "'", "\\": "\\", "%": "%"}
ORIGINS = ("explicit_other", "explicit_zero", "explicit_first", "explicit_missing",
           "implicit_zero", "implicit_first")


@dataclass(frozen=True)
class Token:
    value: str
    kind: str
    start: int
    end: int


def tokenize(line):
    tokens = []
    i = 0
    while i < len(line):
        char = line[i]
        if char.isspace():
            i += 1
            continue
        if char == "%":
            break
        start = i
        if char in ",{}":
            i += 1
            tokens.append(Token(char, char, start, i))
            continue
        if char in "\"'":
            quote = char
            chars = []
            i += 1
            while i < len(line) and line[i] != quote:
                char = line[i]
                if char == "\\":
                    i += 1
                    if i >= len(line) or line[i] not in ESCAPES:
                        raise ValueError(f"第 {i+1} 字符的转义不受支持")
                    char = ESCAPES[line[i]]
                chars.append(char)
                i += 1
            if i == len(line):
                raise ValueError(f"第 {start+1} 字符的引号未闭合")
            i += 1
            tokens.append(Token("".join(chars), "quoted", start, i))
        else:
            match = WORD.match(line, i)
            i = match.end()
            tokens.append(Token(match.group(), "word", start, i))
    return tokens


def scalar(token):
    return token.kind in ("quoted", "word")


def groups(tokens, line, allow_tabs=False):
    """Split on syntactic commas; dense rows may also use an unquoted tab."""
    group = []
    for tok in tokens:
        if tok.kind == ",":
            if not group:
                raise ValueError("逗号之间缺少字段，请用 ? 指明缺值")
            yield group
            group = []
            continue
        if allow_tabs and group and "\t" in line[group[-1].end:tok.start]:
            yield group
            group = []
        group.append(tok)
    if not group:
        raise ValueError("末尾缺少字段")
    yield group


def one(group):
    if len(group) != 1 or not scalar(group[0]):
        raise ValueError("此处应有一个值，含空格或标点的标签请加引号")
    return group[0]


@dataclass
class Attribute:
    name: str
    type: str
    levels: tuple = ()
    counts: dict = field(default_factory=lambda: dict.fromkeys(ORIGINS, 0))

    def __post_init__(self):
        self.allowed = frozenset(self.levels)

    @property
    def default(self):
        return self.levels[0] if self.levels else "0"

    def resolve(self, token, missing):
        if token is None:
            return self.default, "implicit_first" if self.levels else "implicit_zero"
        value = token.value
        if token.kind == "word" and value == "?":
            return missing, "explicit_missing"
        if self.levels:
            if value not in self.allowed:
                raise ValueError(f"{self.name!r} 未声明标签 {value!r}")
            return value, "explicit_first" if value == self.default else "explicit_other"
        if not NUMBER.fullmatch(value):
            raise ValueError(f"{self.name!r} 需要十进制数，读到 {value!r}")
        mantissa = re.split("[eE]", value, maxsplit=1)[0]
        zero = not mantissa.strip("+-.0")
        return value, "explicit_zero" if zero else "explicit_other"

    def describe(self, index):
        return {"index": index, "name": self.name, "type": self.type,
                "levels": self.levels, "sparse_default": self.default, "counts": self.counts}


def read_attribute(tokens, line):
    if len(tokens) < 3 or not scalar(tokens[1]) or not tokens[1].value:
        raise ValueError("属性声明缺少名称或类型")
    name = tokens[1].value
    spec = tokens[2:]
    if len(spec) == 1:
        kind = spec[0].value.lower()
        if spec[0].kind != "word" or kind not in {"numeric", "real", "integer"}:
            raise ValueError(f"{name!r} 的属性类型 {kind!r} 不受支持")
        return Attribute(name, kind)
    if spec[0].kind != "{" or spec[-1].kind != "}":
        raise ValueError(f"{name!r} 的属性声明不受支持")
    levels = tuple(one(group).value for group in groups(spec[1:-1], line))
    if len(set(levels)) != len(levels):
        raise ValueError(f"{name!r} 有重复标签")
    return Attribute(name, "nominal", levels)


def read_instance(tokens, line, width):
    if tokens[0].kind != "{":
        values = [one(group) for group in groups(tokens, line, allow_tabs=True)]
        if len(values) != width:
            raise ValueError(f"密行有 {len(values)} 个值，需要 {width} 个")
        return "dense", values
    if tokens[-1].kind != "}":
        raise ValueError("稀疏行应以 } 结束")
    values = [None] * width
    prev = -1
    if len(tokens) > 2:
        for pair in groups(tokens[1:-1], line):
            if (len(pair) != 2 or pair[0].kind != "word" or not INDEX.fullmatch(pair[0].value)
                    or not scalar(pair[1]) or pair[0].end == pair[1].start):
                raise ValueError("稀疏条目应为零起始列索引、空白和值")
            index = int(pair[0].value)
            if index <= prev or index >= width:
                raise ValueError(f"列索引 {index} 越界、重复或未严格递增（共 {width} 列）")
            values[index] = pair[1]
            prev = index
    return "sparse", values


def missing_marker(attributes):
    levels = {level for attr in attributes for level in attr.levels}
    marker = "?"
    number = 0
    while marker in levels:
        number += 1
        marker = f"?~{number}"
    return marker


def write_tables(source, data, origins):
    relation = None
    attributes = []
    names = set()
    missing = None
    rows = {"total": 0, "dense": 0, "sparse": 0}
    line_number = 0
    try:
        for line_number, line in enumerate(source, 1):
            line = line.rstrip("\r\n")
            tokens = tokenize(line)
            if not tokens:
                continue
            if missing is not None:
                kind, values = read_instance(tokens, line, len(attributes))
                cells = [attr.resolve(value, missing) for attr, value in zip(attributes, values)]
                data.writerow(value for value, _ in cells)
                origins.writerow(origin for _, origin in cells)
                for attr, (_, origin) in zip(attributes, cells):
                    attr.counts[origin] += 1
                rows[kind] += 1
                rows["total"] += 1
                continue
            command = tokens[0].value.lower() if tokens[0].kind == "word" else ""
            if relation is None:
                if command != "@relation" or len(tokens) != 2 or not scalar(tokens[1]) or not tokens[1].value:
                    raise ValueError("需要 @relation 及关系名称")
                relation = tokens[1].value
            elif command == "@attribute":
                attr = read_attribute(tokens, line)
                if attr.name in names:
                    raise ValueError(f"重复属性 {attr.name!r}")
                attributes.append(attr)
                names.add(attr.name)
            elif command == "@data" and len(tokens) == 1 and attributes:
                missing = missing_marker(attributes)
                for writer in (data, origins):
                    writer.writerow(attr.name for attr in attributes)
            else:
                raise ValueError("需要 @attribute 或列声明之后的 @data")
        if missing is None:
            raise ValueError("文件结束前未读到有效的 @data")
    except ValueError as error:
        raise ValueError(f"行 {max(1,line_number)}：{error}") from error
    return {"format_version": 1, "relation": relation, "rows": rows, "missing_csv": missing,
            "attributes": [attr.describe(i) for i, attr in enumerate(attributes)]}


def open_csv_file(path, mode):
    if path.suffix == ".gz":
        return gzip.open(path, mode+"t", encoding="utf-8", newline="", compresslevel=3)
    return path.open(mode, encoding="utf-8", newline="")


def convert(input_path, output_dir, compressed=False):
    suffix = ".csv.gz" if compressed else ".csv"
    if os.path.lexists(output_dir):
        raise FileExistsError(f"输出路径已存在，请指定新的目录：{output_dir}")
    with TemporaryDirectory(prefix=".unfold-", dir=output_dir.parent) as temp:
        stage = Path(temp) / "tables"
        stage.mkdir()
        with (input_path.open(encoding="utf-8-sig") as source,
              open_csv_file(stage/("data"+suffix), "w") as data,
              open_csv_file(stage/("origins"+suffix), "w") as origins):
            meta = write_tables(source, csv.writer(data), csv.writer(origins))
        (stage/"dictionary.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2)+"\n",
                                             encoding="utf-8")
        stage.rename(output_dir)
    return meta


def main():
    parser = argparse.ArgumentParser(description="展开 ARFF，导出 CSV、逐格来源及属性字典")
    parser.add_argument("input", type=Path, help="UTF-8 ARFF")
    parser.add_argument("output", type=Path, help="新的结果目录（父目录须存在）")
    parser.add_argument("--gzip", action="store_true", help="以 .csv.gz 流式写出两张表")
    args = parser.parse_args()
    try:
        meta = convert(args.input, args.output, args.gzip)
    except (OSError, ValueError) as err:
        print(f"转换失败：{err}", file=sys.stderr)
        return 2
    print(f"{meta['relation']} · {meta['rows']['total']} 行 × {len(meta['attributes'])} 列 → {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
