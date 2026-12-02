"""Pocket Linker: a deterministic teaching linker for small JSON objects."""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

SPACE = 1 << 32
MAX_IMAGE = 16 << 20
IDENTIFIER = re.compile(r"[a-zA-Z_.$][a-zA-Z0-9_.$-]*")
KINDS = {f"{mode}{bits}": (bits // 8, mode == "PC")
         for mode in ("ABS", "PC") for bits in (8, 16, 32)}


class LinkError(ValueError):
    """A diagnosed input or link error."""


@dataclass(frozen=True)
class Section:
    name: str
    align: int
    data: bytes


@dataclass(frozen=True)
class Symbol:
    name: str
    binding: str
    section: str
    offset: int


@dataclass(frozen=True)
class Relocation:
    section: str
    offset: int
    kind: str
    symbol: str
    addend: int


@dataclass
class ObjectFile:
    name: str
    sections: dict[str, Section]
    symbols: list[Symbol]
    relocations: list[Relocation]


def fields(value, required, optional, where):
    if not isinstance(value, dict):
        raise LinkError(f"{where}: expected a JSON object")
    missing = required - value.keys()
    extra = value.keys() - required - optional
    if missing:
        raise LinkError(f"{where}: missing {', '.join(sorted(missing))}")
    if extra:
        raise LinkError(f"{where}: unknown field {', '.join(sorted(extra))}")


def ident(value, where):
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise LinkError(f"{where}: invalid identifier {value!r}")
    return value


def integer(value, where, low=None, high=None):
    if type(value) is not int:
        raise LinkError(f"{where}: expected integer")
    if (low is not None and value < low) or (high is not None and value > high):
        raise LinkError(f"{where}: integer {value} outside [{low}, {high}]")
    return value


def array(item, key, where):
    result = item.get(key, [])
    if not isinstance(result, list):
        raise LinkError(f"{where}.{key}: expected array")
    return result


def parse_object(raw):
    fields(raw, {"object", "sections"}, {"symbols", "relocations"}, "object file")
    name = ident(raw["object"], "object")
    sections = {}
    for i, item in enumerate(array(raw, "sections", name)):
        path = f"{name}.sections[{i}]"
        fields(item, {"name", "hex"}, {"align"}, path)
        label = ident(item["name"], path + ".name")
        if label in sections:
            raise LinkError(f"{path}: duplicate section {label}")
        align = integer(item.get("align", 1), path + ".align", 1, SPACE)
        if align & (align - 1):
            raise LinkError(f"{path}: alignment must be a power of two")
        if not isinstance(item["hex"], str):
            raise LinkError(f"{path}: expected hex string")
        try:
            data = bytes.fromhex(item["hex"])
        except ValueError as error:
            raise LinkError(f"{path}: invalid hex bytes") from error
        if len(data) > MAX_IMAGE:
            raise LinkError(f"{path}: section exceeds image limit")
        sections[label] = Section(label, align, data)
    if not sections:
        raise LinkError(f"{name}: expected at least one section")

    def location(item, path):
        section = ident(item["section"], path + ".section")
        if section not in sections:
            raise LinkError(f"{path}: unknown section {section}")
        offset = integer(item["offset"], path + ".offset", 0, len(sections[section].data))
        return section, offset

    symbols = []
    defined = set()
    for i, item in enumerate(array(raw, "symbols", name)):
        path = f"{name}.symbols[{i}]"
        fields(item, {"name", "binding", "section", "offset"}, set(), path)
        label = ident(item["name"], path + ".name")
        if label in defined:
            raise LinkError(f"{path}: duplicate definition {label}")
        if item["binding"] not in ("local", "strong", "weak"):
            raise LinkError(f"{path}: invalid binding")
        section, offset = location(item, path)
        defined.add(label)
        symbols.append(Symbol(label, item["binding"], section, offset))

    relocs = []
    spans = []
    for i, item in enumerate(array(raw, "relocations", name)):
        path = f"{name}.relocations[{i}]"
        fields(item, {"section", "offset", "type", "symbol"}, {"addend"}, path)
        section, offset = location(item, path)
        kind = item["type"]
        if not isinstance(kind, str) or kind not in KINDS:
            raise LinkError(f"{path}: invalid relocation type {kind!r}")
        width, _ = KINDS[kind]
        if offset + width > len(sections[section].data):
            raise LinkError(f"{path}: {kind} field extends past {section}")
        target = ident(item["symbol"], path + ".symbol")
        addend = integer(item.get("addend", 0), path + ".addend")
        relocs.append(Relocation(section, offset, kind, target, addend))
        spans.append((section, offset, offset + width))
    previous = None
    for span in sorted(spans):
        if previous and span[0] == previous[0] and span[1] < previous[2]:
            raise LinkError(f"{name}:{span[0]}+{span[1]}: overlapping relocation fields")
        previous = span
    return ObjectFile(name, sections, symbols, relocs)


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise LinkError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_object(path):
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
        return parse_object(raw)
    except (ValueError, RecursionError) as error:
        raise LinkError(f"{path}: {error}") from error


def layout(objects, base):
    groups = {}
    for obj in objects:
        for section in obj.sections.values():
            groups.setdefault(section.name, []).append((obj.name, section))
    image = bytearray()
    addresses = {}
    rows = []
    for members in groups.values():
        for owner, section in members:
            cursor = base + len(image)
            address = (cursor + section.align - 1) & -section.align
            end = address + len(section.data)
            if address >= SPACE or end > SPACE:
                raise LinkError(f"{owner}:{section.name}: exceeds 32-bit address space")
            if end - base > MAX_IMAGE:
                raise LinkError(f"{owner}:{section.name}: exceeds {MAX_IMAGE}-byte image limit")
            padding = address - cursor
            image.extend(bytes(padding))
            image.extend(section.data)
            addresses[owner, section.name] = address
            rows.append({"object": owner, "section": section.name, "align": section.align,
                         "address": address, "image_offset": address - base, "size": len(section.data),
                         "padding_before": padding})
    return image, addresses, rows


def resolve(objects, addresses):
    globals_by_name = {}
    locals_by_owner = {}
    definitions = []
    for obj in objects:
        for sym in obj.symbols:
            address = addresses[obj.name, sym.section] + sym.offset
            if address >= SPACE:
                raise LinkError(f"{obj.name}:{sym.name}: label exceeds 32-bit address space")
            definition = {"object": obj.name, "name": sym.name, "binding": sym.binding,
                          "section": sym.section, "offset": sym.offset, "address": address}
            definitions.append(definition)
            if sym.binding == "local":
                locals_by_owner[obj.name, sym.name] = definition
                continue
            prev = globals_by_name.get(sym.name)
            if prev and prev["binding"] == sym.binding == "strong":
                raise LinkError(f"{sym.name}: multiple strong definitions in {prev['object']} and {obj.name}")
            if prev is None or sym.binding == "strong":
                globals_by_name[sym.name] = definition
    for row in definitions:
        row["selected"] = row["binding"] == "local" or globals_by_name[row["name"]] is row
    return globals_by_name, locals_by_owner, definitions


def link(objects, base=0):
    integer(base, "base", 0, SPACE - 1)
    if not objects:
        raise LinkError("no input objects")
    if len({obj.name for obj in objects}) != len(objects):
        raise LinkError("duplicate object identifier")
    image, addresses, sections = layout(objects, base)
    public, private, symbols = resolve(objects, addresses)
    patches = []
    for obj in objects:
        for rel in obj.relocations:
            place = addresses[obj.name, rel.section] + rel.offset
            origin = f"{obj.name}:{rel.section}+{rel.offset}"
            target = private.get((obj.name, rel.symbol)) or public.get(rel.symbol)
            if target is None:
                raise LinkError(f"{origin}: undefined symbol {rel.symbol}")
            width, relative = KINDS[rel.kind]
            value = target["address"] + rel.addend - (place if relative else 0)
            try:
                encoded = value.to_bytes(width, "little", signed=relative)
            except OverflowError as error:
                raise LinkError(f"{origin}: {rel.kind} overflow ({value}) referencing {rel.symbol}") from error
            index = place - base
            original = image[index:index + width].hex()
            image[index:index + width] = encoded
            patches.append({"object": obj.name, "section": rel.section, "offset": rel.offset,
                            "type": rel.kind, "symbol": rel.symbol, "bound_object": target["object"],
                            "S": target["address"], "A": rel.addend, "P": place, "value": value,
                            "before": original, "written": encoded.hex()})
    table = {"format": "pocket-link-map/1", "base": base, "size": len(image),
             "sha256": hashlib.sha256(image).hexdigest(), "sections": sections,
             "symbols": symbols, "patches": patches}
    return bytes(image), table


def publish(output, image, table):
    # Both files become visible together. A failing write leaves the old ZIP in place.
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".pocket-", delete=False) as stream:
            tmp = Path(stream.name)
            with zipfile.ZipFile(stream, "w") as archive:
                for name, content in (("image.bin", image),
                                      ("map.json", (json.dumps(table, indent=2) + "\n").encode())):
                    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    archive.writestr(info, content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, output)
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("objects", nargs="+", type=Path, help="input object JSONs in link order")
    parser.add_argument("--base", type=lambda s: int(s, 0), default=0, help="load address (e.g. 0x101)")
    parser.add_argument("-o", "--output", type=Path, required=True, help="ZIP containing image.bin and map.json")
    args = parser.parse_args()
    try:
        try:
            existing = args.output.stat()
        except FileNotFoundError:
            existing = None
        if existing is not None and any(os.path.samestat(existing, f.stat()) for f in args.objects):
            raise LinkError("output path would replace an input object")
        image, table = link([read_object(f) for f in args.objects], args.base)
        publish(args.output, image, table)
    except (OSError, LinkError) as error:
        parser.exit(2, f"pocket-linker: {error}\n")
    print(f"{args.output}: {len(image)} bytes at {args.base:#x}, {len(table['patches'])} patches")
    print("image SHA-256", table["sha256"])


if __name__ == "__main__":
    main()
