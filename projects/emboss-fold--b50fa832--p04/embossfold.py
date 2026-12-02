#!/usr/bin/env python3
"""Pack intact PEF sections into bound volumes and trace each physical sheet."""
from __future__ import annotations

import argparse
import csv
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

from lxml import etree as ET

PEF = "{http://www.daisy.org/ns/2008/pef}"
DC = "{http://purl.org/dc/elements/1.1/}"
FIELDS = ("cols", "rows", "rowgap", "duplex")


class PlanError(ValueError):
    pass


@dataclass(frozen=True)
class Layout:
    cols: int
    rows: int
    rowgap: int
    duplex: bool

    def attributes(self):
        return dict(cols=str(self.cols), rows=str(self.rows), rowgap=str(self.rowgap),
                    duplex=str(self.duplex).lower())


@dataclass(frozen=True)
class Page:
    number: int
    position: int
    element: ET._Element
    digest: str


@dataclass(frozen=True)
class Sheet:
    number: int
    front: Page
    back: Page | None


@dataclass(frozen=True)
class Section:
    volume: int
    number: int
    element: ET._Element
    layout: Layout
    sheets: tuple[Sheet, ...]


def integer(value, label, minimum):
    if value is None or not re.fullmatch(r"[+-]?[0-9]+", value.strip()):
        raise PlanError(f"{label} must be an integer >= {minimum}")
    n = int(value)
    if n < minimum:
        raise PlanError(f"{label} must be >= {minimum}, got {n}")
    return n


def read_layout(element, parent, label):
    attrs = parent.attributes() if parent else {}
    attrs.update(element.attrib)
    values = [integer(attrs.get(k), f"{label} @{k}", 0 if k == "rowgap" else 1)
              for k in FIELDS[:3]]
    value = attrs.get("duplex", "").strip()
    if value not in ("true", "false", "1", "0"):
        raise PlanError(f"{label} @duplex must be true, false, 1 or 0")
    return Layout(*values, value in ("true", "1"))


def children(element, tag, label, minimum=1):
    if element.text and element.text.strip():
        raise PlanError(f"{label}: unexpected text outside a row")
    result = []
    for child in element:
        if isinstance(child.tag, str):
            if child.tag != PEF + tag:
                raise PlanError(f"{label}: unsupported child {child.tag}, expected {tag}")
            result.append(child)
        if child.tail and child.tail.strip():
            raise PlanError(f"{label}: unexpected text outside a row")
    if len(result) < minimum:
        raise PlanError(f"{label}: at least one {tag} is required")
    return result


def check_attributes(element, allowed, label, foreign=True):
    for key in element.attrib:
        if key not in allowed and not (foreign and key.startswith("{") and not key.startswith(PEF)):
            raise PlanError(f"{label}: unsupported attribute {key}")


def page_data(element, number, position, layout, label):
    check_attributes(element, ("rowgap",), label)
    default_gap = integer(element.get("rowgap", str(layout.rowgap)), f"{label} @rowgap", 0)
    rows = []
    height = 0
    for i, row in enumerate(children(element, "row", label, 0), 1):
        row_label = f"{label}/r{i}"
        check_attributes(row, ("rowgap",), row_label)
        if any(isinstance(child.tag, str) for child in row):
            raise PlanError(f"{row_label}: unsupported markup inside a braille row")
        cells = "".join(row.itertext())
        if any(not 0x2800 <= ord(c) <= 0x28ff for c in cells):
            raise PlanError(f"{row_label}: row contains a non-braille character")
        if len(cells) > layout.cols:
            raise PlanError(f"{row_label}: {len(cells)} cells exceed {layout.cols} columns")
        gap = integer(row.get("rowgap", str(default_gap)), f"{row_label} @rowgap", 0)
        rows.append([cells, gap])
        height += 4 + gap
    if height > 4 * layout.rows:
        raise PlanError(f"{label}: {height} quarter-rows exceed height {4 * layout.rows}")
    raw = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    return Page(number, position, element, sha256(raw).hexdigest())


def read_book(path, schema=None):
    parser = ET.XMLParser(resolve_entities=False, load_dtd=False, no_network=True)
    tree = ET.parse(str(path), parser)
    if tree.docinfo.doctype:
        raise PlanError("PEF input must have no DOCTYPE")
    if tree.docinfo.encoding.upper().replace("-", "") not in ("UTF8", "UTF16", "UTF16LE", "UTF16BE"):
        raise PlanError("PEF input encoding must be UTF-8 or UTF-16")
    if schema is not None:
        schema.assertValid(tree)
    root = tree.getroot()
    if root.tag != PEF + "pef" or root.get("version") != "2008-1":
        raise PlanError("expected a PEF 2008-1 document in the PEF namespace")
    if [e.tag for e in root if isinstance(e.tag, str)] != [PEF+"head", PEF+"body"]:
        raise PlanError("expected one head followed by one body")
    check_attributes(root, ("version",), "pef")
    head, body = root.find(PEF+"head"), root.find(PEF+"body")
    meta = head.findall(PEF+"meta")
    if len(meta) != 1 or len(meta[0].findall(DC+"identifier")) != 1:
        raise PlanError("head requires one meta with one dc:identifier")
    formats = meta[0].findall(DC+"format")
    if len(formats) != 1 or (formats[0].text or "").strip() != "application/x-pef+xml":
        raise PlanError("meta requires one dc:format equal to application/x-pef+xml")
    check_attributes(body, (), "body")
    sections = []
    page_number = 0
    for v, volume in enumerate(children(body, "volume", "body"), 1):
        label = f"v{v}"
        check_attributes(volume, FIELDS, label, foreign=False)
        default = read_layout(volume, None, label)
        sheet_number = 0
        for s, element in enumerate(children(volume, "section", label), 1):
            label = f"v{v}/s{s}"
            check_attributes(element, FIELDS, label)
            layout = read_layout(element, default, label)
            pages = []
            for p, node in enumerate(children(element, "page", label), 1):
                page_number += 1
                pages.append(page_data(node, page_number, p, layout, f"{label}/p{p}"))
            stride = 2 if layout.duplex else 1
            sheets = []
            for i in range(0, len(pages), stride):
                sheet_number += 1
                back = pages[i+1] if stride == 2 and i+1 < len(pages) else None
                sheets.append(Sheet(sheet_number, pages[i], back))
            sections.append(Section(v, s, element, layout, tuple(sheets)))
    return tree, sections


def pack(sections, budget, max_cols=None, max_rows=None):
    if budget < 1:
        raise PlanError("sheets per volume must be positive")
    volumes = []
    used = 0
    geometry = None
    for section in sections:
        layout = section.layout
        label = f"source v{section.volume}/s{section.number}"
        if (max_cols is not None and layout.cols > max_cols or
                max_rows is not None and layout.rows > max_rows):
            raise PlanError(f"{label}: {layout.cols} columns × {layout.rows} rows exceed equipment limit")
        cost = len(section.sheets)
        if cost > budget:
            raise PlanError(f"{label}: intact section needs {cost} sheets, budget is {budget}")
        size = layout.cols, layout.rows
        if size != geometry or used + cost > budget:
            volumes.append([])
            used = 0
            geometry = size
        volumes[-1].append((section, section.sheets))
        used += cost
    return volumes


def requested_sheets(sections, selectors):
    available = {(s.volume, sh.number) for s in sections for sh in s.sheets}
    requested = set()
    for spec in selectors:
        m = re.fullmatch(r"([1-9][0-9]*):([1-9][0-9]*)(?:-([1-9][0-9]*))?", spec)
        if not m:
            raise PlanError(f"invalid selection {spec!r}, use V:S or V:S-E")
        v, first, last = int(m[1]), int(m[2]), int(m[3] or m[2])
        if first > last or (v, first) not in available or (v, last) not in available:
            raise PlanError(f"selection {spec!r} outside source volume sheet range")
        requested.update((v, i) for i in range(first, last + 1))
    return requested


def select_sheets(sections, requested):
    volumes = []
    previous = None
    for section in sections:
        sheets = tuple(sh for sh in section.sheets if (section.volume, sh.number) in requested)
        if sheets:
            group = section.volume, section.layout.cols, section.layout.rows
            if previous != group:
                volumes.append([])
                previous = group
            volumes[-1].append((section, sheets))
    return volumes


def copy_with_bindings(source, parent):
    # An extension may use a prefix only in attribute text. Transplanting an
    # existing node lets libxml2 discard such declarations or merge aliases.
    # Construct each node under its final parent with the original bindings.
    inherited = parent.nsmap
    declarations = {prefix: uri for prefix, uri in source.nsmap.items()
                    if inherited.get(prefix) != uri}
    copied = ET.SubElement(parent, source.tag, attrib=source.attrib, nsmap=declarations)
    copied.text, copied.tail = source.text, source.tail
    for child in source:
        if isinstance(child.tag, str):
            copy_with_bindings(child, copied)
        else:
            copied.append(deepcopy(child))
    return copied


def materialize(tree, plan):
    output = deepcopy(tree.getroot())
    body = output.find(PEF+"body")
    for old in list(body):
        body.remove(old)
    rows = []
    for v, sections in enumerate(plan, 1):
        volume = ET.SubElement(body, PEF+"volume", **sections[0][0].layout.attributes())
        number = 0
        for s, (source, selected) in enumerate(sections, 1):
            section = copy_with_bindings(source.element, volume)
            section.attrib.update(source.layout.attributes())
            keep = {p.position for sheet in selected for p in (sheet.front, sheet.back) if p}
            for index, page in enumerate(section.findall(PEF+"page"), 1):
                if index not in keep:
                    section.remove(page)
            for sh in selected:
                number += 1
                back = sh.back
                state = "source-page" if back else ("duplex-section-end" if source.layout.duplex else "simplex")
                rows.append(dict(volume=v, sheet=number, section=s,
                                 source_volume=source.volume, source_sheet=sh.number,
                                 source_section=source.number, **source.layout.attributes(),
                                 recto_page=sh.front.number, recto_section_page=sh.front.position,
                                 recto_sha256=sh.front.digest, verso_state=state,
                                 verso_page=back.number if back else "",
                                 verso_section_page=back.position if back else "",
                                 verso_sha256=back.digest if back else ""))
    return output, rows


def positive_arg(raw):
    try:
        return integer(raw, "value", 1)
    except PlanError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def write_bundle(out, root, rows, schema):
    if os.path.lexists(out):
        raise PlanError(f"output already exists: {out}")
    if schema is not None:
        schema.assertValid(root)
    temp = Path(tempfile.mkdtemp(prefix=".embossfold-", dir=out.parent))
    try:
        (temp/"book.pef").write_bytes(ET.tostring(root, encoding="UTF-8", xml_declaration=True))
        with (temp/"sheets.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        os.rename(temp, out)
    finally:
        if temp.exists():
            shutil.rmtree(temp)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    p = subs.add_parser("pack", help="repack intact ordered sections under a sheet limit")
    p.add_argument("--sheets-per-volume", required=True, type=positive_arg)
    p.add_argument("--max-cols", type=positive_arg, help="maximum supported width in cells")
    p.add_argument("--max-rows", type=positive_arg, help="maximum supported height in braille rows")
    r = subs.add_parser("replace", help="extract physical sheets from a source PEF")
    r.add_argument("--sheet", action="append", required=True, metavar="V:S[-E]",
                   help="source volume and inclusive sheet number(s), repeatable")
    v = subs.add_parser("verify", help="verify a finished PEF and sheet ledger against the source")
    v.add_argument("job", type=Path, metavar="JOB", help="directory containing book.pef and sheets.csv")
    intent = v.add_mutually_exclusive_group(required=True)
    intent.add_argument("--sheets-per-volume", type=positive_arg, help="original pack budget")
    intent.add_argument("--sheet", action="append", metavar="V:S[-E]", help="original replacement selection")
    for sub in (p, r, v):
        sub.add_argument("input", type=Path)
        sub.add_argument("--schema", type=Path, help="validate input and output using local PEF Relax NG")
    for sub in (p, r):
        sub.add_argument("--out", required=True, type=Path, help="new output directory")
    args = parser.parse_args(argv)
    try:
        schema = ET.RelaxNG(ET.parse(str(args.schema))) if args.schema else None
        tree, sections = read_book(args.input, schema)
        if args.command == "verify":
            from verify_job import verify
            output_tree, _ = read_book(args.job/"book.pef", schema)
            requested = requested_sheets(sections, args.sheet) if args.sheet else None
            print(verify(tree, output_tree, args.job/"sheets.csv", args.sheets_per_volume, requested))
            return 0
        if args.command == "pack":
            plan = pack(sections, args.sheets_per_volume, args.max_cols, args.max_rows)
        else:
            plan = select_sheets(sections, requested_sheets(sections, args.sheet))
        output, rows = materialize(tree, plan)
        write_bundle(args.out, output, rows, schema)
    except (OSError, ValueError, ET.Error, csv.Error) as exc:
        print(f"embossfold: {exc}", file=sys.stderr)
        return 2
    pages = sum(1 + (row["verso_state"] == "source-page") for row in rows)
    print(f"{len(plan)} volume(s), {len(rows)} physical sheet(s), {pages} source page(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
