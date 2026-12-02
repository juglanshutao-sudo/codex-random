"""Verify a saved Pocket Linker image and map against the original objects."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import zipfile

from linker import LinkError, MAX_IMAGE, SPACE, read_object, unique_fields


def reconstruct(objects, base):
    """Build an independent reference using section slices and struct field encoding."""
    if not 0 <= base < SPACE:
        raise LinkError("base outside 32-bit address space")
    if len({obj.name for obj in objects}) != len(objects):
        raise LinkError("duplicate object identifier")
    image = bytearray()
    sections, symbols, patches = [], [], []
    starts = {}
    groups = dict.fromkeys(group for obj in objects for group in obj.sections)
    for group in groups:
        for obj in objects:
            section = obj.sections.get(group)
            if section is None:
                continue
            cursor = base + len(image)
            padding = -cursor % section.align
            start = cursor + padding
            end = start + len(section.data)
            if start >= SPACE or end > SPACE or end - base > MAX_IMAGE:
                raise LinkError(f"{obj.name}:{group}: section exceeds image bounds")
            image.extend(bytes(padding))
            starts[obj.name, group] = start
            sections.append(dict(object=obj.name, section=group, align=section.align,
                                 address=start, image_offset=start-base,
                                 size=len(section.data), padding_before=padding))
            image.extend(section.data)
    by_name = {}
    for obj in objects:
        for sym in obj.symbols:
            address = starts[obj.name, sym.section] + sym.offset
            if address >= SPACE:
                raise LinkError(f"{obj.name}:{sym.name}: label exceeds address space")
            row = dict(object=obj.name, name=sym.name, binding=sym.binding,
                       section=sym.section, offset=sym.offset, address=address)
            symbols.append(row)
            by_name.setdefault(sym.name, []).append(row)
    for name, candidates in by_name.items():
        strong = [s for s in candidates if s["binding"] == "strong"]
        if len(strong) > 1:
            raise LinkError(f"{name}: multiple strong definitions")
        public = strong or [s for s in candidates if s["binding"] == "weak"]
        for s in candidates:
            s["selected"] = s["binding"] == "local" or bool(public and public[0] is s)
    formats = {"ABS8":"B", "ABS16":"H", "ABS32":"I", "PC8":"b", "PC16":"h", "PC32":"i"}
    for obj in objects:
        for rel in obj.relocations:
            visible = [s for s in by_name.get(rel.symbol, []) if s["selected"] and
                       (s["binding"] != "local" or s["object"] == obj.name)]
            if not visible:
                raise LinkError(f"{obj.name}: undefined symbol {rel.symbol}")
            target = min(visible, key=lambda s: s["binding"] != "local")
            place = starts[obj.name, rel.section] + rel.offset
            value = target["address"] + rel.addend
            if rel.kind.startswith("PC"):
                value -= place
            field = struct.pack("<" + formats[rel.kind], value)
            index = place - base
            old = image[index:index+len(field)]
            patches.append(dict(object=obj.name, section=rel.section, offset=rel.offset,
                                type=rel.kind, symbol=rel.symbol, bound_object=target["object"],
                                S=target["address"], A=rel.addend, P=place, value=value,
                                before=old.hex(), written=field.hex()))
            image[index:index+len(field)] = field
    table = dict(format="pocket-link-map/1", base=base, size=len(image),
                 sha256=hashlib.sha256(image).hexdigest(), sections=sections,
                 symbols=symbols, patches=patches)
    return image, table


def inspect_byte(image, table, address):
    index = address - table["base"]
    if not 0 <= index < len(image):
        raise LinkError(f"{address:#x} outside image")
    result = dict(address=address, image_offset=index, byte=f"{image[index]:02x}")
    for sec in table["sections"]:
        start = sec["address"]
        if start - sec["padding_before"] <= address < start + sec["size"]:
            result.update(object=sec["object"], section=sec["section"])
            if address < start:
                return dict(result, kind="padding", aligned_start=start)
            result.update(kind="source", section_offset=address-start)
            break
    for patch in table["patches"]:
        i = address - patch["P"]
        if not 0 <= i < len(patch["written"]) // 2:
            continue
        candidates = [s for s in table["symbols"] if s["name"] == patch["symbol"]]
        winner = next(s for s in candidates if s["object"] == patch["bound_object"])
        choices = []
        for s in candidates:
            if s is winner:
                why = "bound"
            elif s["binding"] == "local":
                why = "private to another object"
            elif winner["binding"] == "local":
                why = "shadowed by local"
            elif winner["binding"] == "strong":
                why = "overridden by strong"
            else:
                why = "later weak definition"
            choices.append(dict(s, decision=why))
        return dict(result, kind="relocation", input_byte=patch["before"][2*i:2*i+2],
                    field_byte=i, patch=patch, candidates=choices)
    return dict(result, input_byte=result["byte"])


def verify(archive_path, objects, base):
    expected, reference = reconstruct(objects, base)
    with zipfile.ZipFile(archive_path) as archive:
        if sorted(archive.namelist()) != ["image.bin", "map.json"]:
            raise LinkError("archive must contain one image.bin and one map.json")
        if archive.getinfo("image.bin").file_size != len(expected):
            raise LinkError(f"image length mismatch: expected {len(expected)} bytes")
        image = archive.read("image.bin")
        if image != expected:
            offset = next(i for i, byte in enumerate(image) if expected[i] != byte)
            raise LinkError(f"image mismatch at {base+offset:#x}: expected {expected[offset]:02x}, got {image[offset]:02x}")
        table = json.loads(archive.read("map.json"), object_pairs_hook=unique_fields)
    # JSON spelling differentiates booleans, integers and real numbers in a map.
    if not isinstance(table, dict) or set(table) != set(reference):
        raise LinkError("map fields differ from object reconstruction")
    for field, value in reference.items():
        if json.dumps(table[field], sort_keys=True) != json.dumps(value, sort_keys=True):
            raise LinkError(f"map field {field!r} differs from object reconstruction")
    return image, reference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("objects", nargs="+", type=Path)
    parser.add_argument("--base", type=lambda s: int(s, 0), default=0)
    parser.add_argument("--address", type=lambda s: int(s, 0))
    args = parser.parse_args()
    try:
        image, table = verify(args.archive, [read_object(p) for p in args.objects], args.base)
        result = dict(verified=True, size=len(image), sha256=table["sha256"])
        if args.address is not None:
            result["byte"] = inspect_byte(image, table, args.address)
        print(json.dumps(result, indent=2))
    except (ValueError, OSError, RuntimeError, zipfile.BadZipFile, struct.error) as error:
        parser.exit(2, f"inspect-bundle: {error}\n")


if __name__ == "__main__":
    main()
