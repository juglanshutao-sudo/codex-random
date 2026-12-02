"""Read an addressed window from an ODS spreadsheet using Python's standard library."""
import argparse
from dataclasses import dataclass
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

OFFICE = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"
TABLE = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
TEXT = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
CALCEXT = "{urn:org:documentfoundation:names:experimental:calc:xmlns:calcext:1.0}"
MIME = b"application/vnd.oasis.opendocument.spreadsheet"
CELL_LIMIT = 50_000


def address(row, col):
    letters = ""
    while col:
        col, remainder = divmod(col - 1, 26)
        letters = chr(65 + remainder) + letters
    return f"{letters}{row}"


def coordinates(a1):
    match = re.fullmatch(r"([A-Za-z]{1,8})([1-9][0-9]{0,14})", a1)
    if not match:
        raise ValueError(f"Invalid cell address {a1!r}; expected A1 notation")
    col = 0
    for char in match[1].upper():
        col = col * 26 + ord(char) - 64
    return int(match[2]), col


@dataclass(frozen=True)
class Window:
    top: int
    left: int
    bottom: int
    right: int

    @classmethod
    def parse(cls, raw):
        start, colon, end = raw.partition(":")
        top, left = coordinates(start)
        bottom, right = coordinates(end if colon else start)
        if top > bottom or left > right:
            raise ValueError("The window must run from top left to bottom right")
        if (bottom - top + 1) * (right - left + 1) > CELL_LIMIT:
            raise ValueError(f"Select at most {CELL_LIMIT:,} addresses per window")
        return cls(top, left, bottom, right)

    def name(self):
        return f"{address(self.top, self.left)}:{address(self.bottom, self.right)}"


def clipped(start, count, lower, upper):
    """Logical positions of a run intersecting one inclusive axis of the window."""
    return range(max(start, lower), min(start + count - 1, upper) + 1)


def positive(element, name, namespace=TABLE):
    value = element.get(namespace + name, "1")
    if not re.fullmatch(r"[+]?[0-9]{1,18}", value) or int(value) < 1:
        raise ValueError(f"{name} must be a positive whole number of at most 18 digits")
    return int(value)


def paragraph_text(node):
    chunks = [node.text or ""]
    for child in node:
        if child.tag == TEXT + "s":
            spaces = positive(child, "c", TEXT)
            if spaces > 100_000:
                raise ValueError("One text:s run exceeds the supported 100,000 spaces")
            chunks.append(" " * spaces)
        elif child.tag == TEXT + "tab":
            chunks.append("\t")
        elif child.tag == TEXT + "line-break":
            chunks.append("\n")
        elif child.tag.startswith(TEXT) and child.tag not in {TEXT + "note", TEXT + "soft-page-break"}:
            chunks.append(paragraph_text(child))
        chunks.append(child.tail or "")
    return "".join(chunks)


ATTRIBUTES = {
    "float": "value", "currency": "value", "percentage": "value",
    "date": "date-value", "time": "time-value", "boolean": "boolean-value",
}


def stored_cell(node):
    paragraphs = [paragraph_text(p) for p in node if p.tag in (TEXT + "p", TEXT + "h")]
    display = "\n".join(paragraphs) if paragraphs else None
    kind = node.get(OFFICE + "value-type")
    formula = node.get(TABLE + "formula")
    if node.get(CALCEXT + "value-type") == "error":
        kind = "error"
        value = node.get(OFFICE + "string-value", display)
    elif kind == "string" or (kind is None and paragraphs and formula is None):
        kind = "string"
        value = node.get(OFFICE + "string-value", display or "")
    elif kind in ATTRIBUTES:
        value = node.get(OFFICE + ATTRIBUTES[kind])
    else:
        value = None
    record = {"kind": "cell", "type": kind, "value": value}
    if formula is not None:
        record.update(formula=formula, cache="present" if value is not None else "absent")
    if kind == "currency" and OFFICE + "currency" in node.attrib:
        record["currency"] = node.attrib[OFFICE + "currency"]
    if display is not None:
        record["display"] = display
    if node.tag == TABLE + "covered-table-cell":
        record["kind"] = "covered"
    elif kind is None and formula is None:
        record["kind"] = "blank"
    return record


class SheetWindow:
    """Store only requested cells and merge origins reaching those coordinates."""

    def __init__(self, window):
        self.window = window
        self.next_row = 1
        self.cells = {}
        self.origins = {}

    def read_row(self, row):
        box = self.window
        first = self.next_row
        row_count = positive(row, "number-rows-repeated")
        self.next_row += row_count
        if first > box.bottom:
            return
        rows = clipped(first, row_count, box.top, box.bottom)
        col = 1
        for cell in row:
            if cell.tag not in (TABLE + "table-cell", TABLE + "covered-table-cell"):
                continue
            if col > box.right:
                break
            count = positive(cell, "number-columns-repeated")
            height = positive(cell, "number-rows-spanned")
            width = positive(cell, "number-columns-spanned")
            merge = height > 1 or width > 1
            if merge:
                if count != 1 or (row_count > 1 and height > 1):
                    raise ValueError(f"Unsupported repeated merged origin at {address(first, col)}")
                # Horizontal merges can repeat independently in otherwise identical rows.
                for origin_row in clipped(first, row_count, box.top - height + 1, box.bottom):
                    origin = address(origin_row, col)
                    for rr in clipped(origin_row, height, box.top, box.bottom):
                        for cc in clipped(col, width, box.left, box.right):
                            if (rr, cc) != (origin_row, col):
                                if (rr, cc) in self.origins:
                                    raise ValueError(f"Overlapping merged ranges at {address(rr, cc)}")
                                self.origins[rr, cc] = origin
            cols = clipped(col, count, box.left, box.right)
            if rows and cols:
                record = stored_cell(cell)
                if merge:
                    record["span"] = {"rows": height, "columns": width}
                if count > 1 or row_count > 1:
                    record["run"] = {"start": address(first, col), "rows": row_count, "columns": count}
                for rr in rows:
                    for cc in cols:
                        self.cells[rr, cc] = record
            col += count

    def records(self):
        box = self.window
        for row in range(box.top, box.bottom + 1):
            for col in range(box.left, box.right + 1):
                result = {"address": address(row, col), **self.cells.get((row, col), {"kind": "missing"})}
                origin = self.origins.get((row, col))
                if origin:
                    result["covered_by"] = origin
                    if result["kind"] != "covered":
                        result["issue"] = "expected-covered-cell"
                elif result["kind"] == "covered":
                    result["issue"] = "covered-without-origin"
                yield result


ROW_PARENTS = {TABLE + s for s in ("table", "table-row-group", "table-header-rows", "table-rows")}


def load_window(path, sheet=None, window=None):
    names = []
    table = active_row = None
    stack = []
    grid = SheetWindow(window) if window else None
    is_spreadsheet = False
    with zipfile.ZipFile(path) as archive:
        if archive.read("mimetype") != MIME:
            raise ValueError("Expected an OpenDocument spreadsheet MIME type")
        with archive.open("content.xml") as content:
            for event, element in ET.iterparse(content, events=("start", "end")):
                if event == "start":
                    parent = stack[-1].tag if stack else None
                    stack.append(element)
                    if element.tag == OFFICE + "spreadsheet" and parent == OFFICE + "body":
                        is_spreadsheet = True
                    if element.tag == TABLE + "table" and parent == OFFICE + "spreadsheet":
                        name = element.get(TABLE + "name")
                        if not name or name in names:
                            raise ValueError("Expected a unique, nonempty name for each sheet")
                        names.append(name)
                        if name == sheet:
                            table = element
                    elif table is not None and element.tag == TABLE + "table-row" and active_row is None:
                        # Check the entire row-group chain so nested subtables are never counted.
                        index = stack.index(table)
                        if all(n.tag in ROW_PARENTS - {TABLE + "table"} for n in stack[index + 1:-1]):
                            active_row = element
                    continue
                if element is active_row:
                    grid.read_row(element)
                    active_row = None
                if element is table:
                    table = None
                stack.pop()
                if active_row is None:
                    element.clear()
                    if stack:
                        stack[-1].remove(element)
    if not is_spreadsheet:
        raise ValueError("No office:spreadsheet body found")
    if grid is not None and sheet not in names:
        raise ValueError(f"Unknown sheet {sheet!r}. Available sheets: {', '.join(names)}")
    return names, grid


def inspect(path, sheet=None, window=None):
    names, grid = load_window(path, sheet, window)
    if grid is None:
        return {"schema": 1, "sheets": names}
    return {"schema": 1, "sheet": sheet, "range": window.name(), "cells": list(grid.records())}


def human(report):
    if "sheets" in report:
        return "\n".join(report["sheets"])
    lines = [f"{report['sheet']}  {report['range']}", "ADDRESS  STATE       STORED VALUE / FORMULA"]
    for cell in report["cells"]:
        parts = [cell.get("type") or "", json.dumps(cell["value"], ensure_ascii=False)
                 if cell.get("value") is not None else ""]
        if "currency" in cell:
            parts.append(cell["currency"])
        if "formula" in cell:
            parts.append(f"{cell['formula']} [cache {cell['cache']}]")
        if "covered_by" in cell:
            parts.append(f"from {cell['covered_by']}")
        if "span" in cell:
            parts.append(f"span {cell['span']['rows']}×{cell['span']['columns']}")
        if "issue" in cell:
            parts.append(f"[{cell['issue']}]")
        lines.append(f"{cell['address']:<8} {cell['kind']:<11} " + " ".join(x for x in parts if x))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (("sheets", "list worksheet names"), ("slice", "extract an inclusive A1 range")):
        cmd = subcommands.add_parser(name, help=help_text)
        cmd.add_argument("workbook", help="local .ods path")
        formats = ("text", "json", "jsonl") if name == "slice" else ("text", "json")
        cmd.add_argument("--format", choices=formats, default="text")
        if name == "slice":
            cmd.add_argument("--sheet", required=True, help="exact sheet name")
            cmd.add_argument("--range", required=True, dest="selection", help="B3:D6 or B3")
    args = parser.parse_args(argv)
    try:
        if args.format == "jsonl":
            _, grid = load_window(args.workbook, args.sheet, Window.parse(args.selection))
            for cell in grid.records():
                print(json.dumps({"sheet": args.sheet, **cell}, ensure_ascii=False))
            return 0
        if args.command == "sheets":
            report = inspect(args.workbook)
        else:
            report = inspect(args.workbook, args.sheet, Window.parse(args.selection))
        print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else human(report))
    except (OSError, ValueError, RuntimeError, KeyError, ET.ParseError, zipfile.BadZipFile) as error:
        parser.exit(2, f"ods-slice: {error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
