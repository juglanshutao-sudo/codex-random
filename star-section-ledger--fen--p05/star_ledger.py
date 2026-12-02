#!/usr/bin/env python3
"""Index CIF 1.1 data blocks, preserving the source span of every cell."""
import argparse
from bisect import bisect_right
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import sys

CIF2_MAGIC = re.compile(r"(?:\xef\xbb\xbf)?#\\#CIF_2\.0(?=[ \t\r\n])")
EOL = re.compile(r"\r\n|\r|\n")
WHITE = re.compile(r"[ \t\r\n]+")
WORD = re.compile(r"[^ \t\r\n]+")
TEXT_END = re.compile(r"(?:\r\n|\r|\n);")
INVALID = re.compile(r"[^\t\n\r -~]")
QUOTES = {"'": "single", '"': "double"}
END_QUOTE = {q: re.compile(re.escape(q) + r"(?=[ \t\r\n]|$)|[\r\n]") for q in QUOTES}


@dataclass(frozen=True)
class Token:
    role: str
    form: str
    value: str
    start: int
    end: int


class Document:
    def __init__(self, data):
        # Latin-1 is a one-byte transport mapping. Reject non-CIF bytes explicitly.
        self.text = data.decode("latin-1")
        self.lines = [0, *(m.end() for m in EOL.finditer(self.text))]
        self.diagnostics = []
        self.blocks = []
        self.sha256 = hashlib.sha256(data).hexdigest()

    def position(self, offset):
        line = bisect_right(self.lines, offset)
        return [line, offset - self.lines[line - 1] + 1]

    def warn(self, code, message, offset):
        self.diagnostics.append({"code": code, "message": message, "at": self.position(offset),
                                 "byte_offset": offset})

    def cell(self, token):
        missing = None
        if token.form == "bare":
            missing = {"?": "unknown", ".": "inapplicable"}.get(token.value)
        return {"value": token.value, "form": token.form, "missing": missing,
                "start": self.position(token.start), "end": self.position(token.end),
                "bytes": [token.start, token.end]}

    def tokens(self):
        text = self.text
        i = 0
        while i < len(text):
            white = WHITE.match(text, i)
            if white:
                i = white.end()
                continue
            start = i
            char = text[i]
            if char == "#":
                newline = EOL.search(text, i)
                i = newline.end() if newline else len(text)
                continue
            if char in QUOTES:
                close = END_QUOTE[char].search(text, i + 1)
                if close is None or close.group() != char:
                    i = close.start() if close else len(text)
                    self.warn("unterminated-quote", "Quote must close on this line before whitespace.", start)
                    yield Token("value", "invalid", text[start:i], start, i)
                else:
                    i = close.end()
                    yield Token("value", QUOTES[char], text[start + 1:i - 1], start, i)
                continue
            if char == ";" and (i == 0 or text[i - 1] in "\r\n"):
                close = TEXT_END.search(text, i + 1)
                if close is None:
                    self.warn("unterminated-text", "Expected a closing semicolon in column 1.", start)
                    yield Token("value", "invalid", text[start:], start, len(text))
                    return
                i = close.end()
                if i < len(text) and text[i] not in " \t\r\n":
                    self.warn("text-separator", "Whitespace must follow the closing semicolon.", i)
                value = EOL.sub("\n", text[start + 1:close.start()])
                yield Token("value", "text", value, start, i)
                continue
            i = WORD.match(text, i).end()
            value = text[start:i]
            lower = value.lower()
            role = "value"
            if value.startswith("_"):
                role = "tag"
                if len(value) == 1 or len(value) > 75:
                    self.warn("tag-length", "Data names must contain 2–75 characters.", start)
            elif lower.startswith(("data_", "save_")):
                role = lower[:4]
                if len(value) > 80 or (role == "data" and len(value) == 5):
                    self.warn("header-length", "Block/frame code must contain 1–75 characters.", start)
            elif lower == "loop_":
                role = "loop"
            elif lower in ("global_", "stop_"):
                role = "reserved"
            elif char in "$[]":
                self.warn("reserved-prefix", "Quote a CIF1 value starting with this character.", start)
            yield Token(role, "bare", value, start, i)

    def parse(self):
        if CIF2_MAGIC.match(self.text):
            self.warn("unsupported-version", "CIF2 has a different lexical grammar.", 0)
            return self
        for bad in INVALID.finditer(self.text):
            self.warn("character", f"Byte 0x{ord(bad.group()):02X} is outside the CIF1 character set.", bad.start())
        for start, end in zip(self.lines, self.lines[1:] + [len(self.text)]):
            if len(self.text[start:end].rstrip("\r\n")) > 2048:
                self.warn("line-length", "CIF1 limits physical lines to 2048 characters.", start + 2048)
        it = iter(self.tokens())
        token = next(it, None)
        block = None
        block_names = {}
        tags = {}
        frame = None

        def register(tag):
            key = tag.value.lower()
            if key in tags:
                self.warn("duplicate-tag", f"{tag.value} previously declared at {self.position(tags[key])}.", tag.start)
            else:
                tags[key] = tag.start

        while token is not None:
            current = token
            token = next(it, None)
            if current.role == "data":
                if frame is not None:
                    self.warn("unclosed-frame", "Save frame reaches the next data block.", frame)
                    frame = None
                name = current.value[5:]
                if name.lower() in block_names:
                    self.warn("duplicate-block", f"Duplicate block code {name!r}.", current.start)
                block_names[name.lower()] = current.start
                block = {"name": name, "header": self.cell(current), "items": []}
                self.blocks.append(block)
                tags = {}
            elif current.role == "save":
                self.warn("save-frame", "Dictionary save frames are outside the CIF data-file profile.", current.start)
                frame = current.start if len(current.value) > 5 else None
            elif frame is not None:
                continue
            elif block is None:
                self.warn("outside-block", "Expected a data_ block header.", current.start)
            elif current.role == "loop":
                columns = []
                while token and token.role == "tag":
                    register(token)
                    columns.append(self.cell(token))
                    token = next(it, None)
                loop = {"kind": "loop", "header": self.cell(current), "columns": columns,
                        "rows": [], "partial_row": []}
                block["items"].append(loop)
                if not columns:
                    self.warn("loop-no-columns", "A loop needs at least one column name.", current.start)
                    continue
                row = []
                while token and token.role == "value":
                    row.append(self.cell(token))
                    if len(row) == len(columns):
                        loop["rows"].append(row)
                        row = []
                    token = next(it, None)
                loop["partial_row"] = row
                if row:
                    missing = [c["value"] for c in columns[len(row):]]
                    self.warn("incomplete-row", f"Row {len(loop['rows']) + 1} is missing {', '.join(missing)}.",
                              row[0]["bytes"][0])
                elif not loop["rows"]:
                    self.warn("empty-loop", "The loop has column names and zero values.", current.start)
            elif current.role == "tag":
                register(current)
                item = {"kind": "pair", "tag": self.cell(current), "cell": None}
                block["items"].append(item)
                if token and token.role == "value":
                    item["cell"] = self.cell(token)
                    token = next(it, None)
                else:
                    self.warn("missing-value", f"Expected one value after {current.value}.", current.start)
            else:
                self.warn("unexpected-token", f"Unexpected {current.value!r} outside a value position.", current.start)
        if frame is not None:
            self.warn("unclosed-frame", "Expected save_ before end of file.", frame)
        self.diagnostics.sort(key=lambda d: d["byte_offset"])
        return self

    def report(self):
        return {"schema": "star-section-ledger/1", "source_sha256": self.sha256,
                "valid": not self.diagnostics, "blocks": self.blocks, "diagnostics": self.diagnostics}


def extract_column(doc, block_name, tag_name):
    blocks = [b for b in doc.blocks if b["name"].lower() == block_name.lower()]
    if len(blocks) != 1:
        raise ValueError(f"Block {block_name!r} has {len(blocks)} matches; need one.")
    block = blocks[0]
    matches = []
    for item in block["items"]:
        if item["kind"] == "pair":
            if item["tag"]["value"].lower() == tag_name.lower():
                matches.append((item, None))
        else:
            for index, column in enumerate(item["columns"]):
                if column["value"].lower() == tag_name.lower():
                    matches.append((item, index))
    if len(matches) != 1:
        raise ValueError(f"Tag {tag_name!r} in {block_name!r} has {len(matches)} matches; need one.")
    item, index = matches[0]
    if index is None:
        raise ValueError(f"{tag_name} is a scalar. Use --json for the complete block.")
    entries = []

    def add(row, partial):
        cell = row[index] if index < len(row) else None
        record = {"row": len(entries) + 1, "partial_row": partial, "cell": cell}
        if cell is not None:
            start, end = cell["bytes"]
            record["source_text"] = doc.text[start:end]
        entries.append(record)

    for row in item["rows"]:
        add(row, False)
    if item["partial_row"]:
        add(item["partial_row"], True)
    return {"schema": "star-section-ledger/column/1", "source_sha256": doc.sha256,
            "block": block["name"], "tag": item["columns"][index],
            "entries": entries, "valid": not doc.diagnostics, "diagnostics": doc.diagnostics}


def summary(doc):
    for block in doc.blocks:
        print(f"data_{block['name']}")
        for item in block["items"]:
            if item["kind"] == "pair":
                cell = item["cell"]
                preview = json.dumps(cell["value"], ensure_ascii=True) if cell else "(absent)"
                print(f"  {item['tag']['value']} = {preview}")
            else:
                names = [col["value"] for col in item["columns"]]
                print(f"  loop at line {item['header']['start'][0]} | {len(item['rows'])} complete rows | {'  '.join(names)}")
    for issue in doc.diagnostics:
        print(f"L{issue['at'][0]} C{issue['at'][1]}  {issue['code']}  {issue['message']}")
    print(f"{len(doc.blocks)} blocks, {len(doc.diagnostics)} diagnostics")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--json", action="store_true", help="write all values, source spans and diagnostics as JSON")
    parser.add_argument("--column", nargs=2, metavar=("BLOCK", "TAG"),
                        help="export one loop column as JSON with original source spellings")
    args = parser.parse_args()
    try:
        doc = Document(args.file.read_bytes()).parse()
    except OSError as error:
        parser.exit(2, f"Input error: {error}\n")
    if args.column:
        try:
            result = extract_column(doc, *args.column)
        except ValueError as error:
            for issue in doc.diagnostics:
                print(f"L{issue['at'][0]} C{issue['at'][1]} {issue['code']}: {issue['message']}", file=sys.stderr)
            parser.exit(2, f"Selection error: {error}\n")
        print(json.dumps(result, ensure_ascii=True, indent=2))
    elif args.json:
        print(json.dumps(doc.report(), ensure_ascii=True, indent=2))
    else:
        summary(doc)
    return int(bool(doc.diagnostics))


if __name__ == "__main__":
    sys.exit(main())
