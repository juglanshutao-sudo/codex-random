"""Read a finished job independently of the packer's cut and sheet model."""
from collections import Counter
import csv
from dataclasses import dataclass
from hashlib import sha256
from itertools import zip_longest
import json

PEF = "{http://www.daisy.org/ns/2008/pef}"


@dataclass(frozen=True)
class Face:
    page: int
    local: int
    rows: tuple

    def digest(self):
        raw = json.dumps(self.rows, ensure_ascii=False, separators=(",", ":")).encode()
        return sha256(raw).hexdigest()


@dataclass
class Leaf:
    volume: int
    sheet: int
    section: int
    layout: dict
    recto: Face
    verso: Face | None = None

    def address(self):
        return self.volume, self.sheet

    def section_address(self):
        return self.volume, self.section


def inspect_sheets(tree):
    """Place pages by parity, starting each section and simplex page on recto."""
    result = []
    ordinal = 0
    for volume_number, vol in enumerate(tree.getroot().find(PEF+"body").findall(PEF+"volume"), 1):
        physical = 0
        for section_number, sec in enumerate(vol.findall(PEF+"section"), 1):
            attrs = dict(vol.attrib) | dict(sec.attrib)
            duplex = attrs["duplex"].strip() in ("true", "1")
            layout = {key: str(int(attrs[key])) for key in ("cols", "rows", "rowgap")}
            layout["duplex"] = str(duplex).lower()
            for local, page in enumerate(sec.findall(PEF+"page"), 1):
                ordinal += 1
                gap = page.get("rowgap", attrs["rowgap"])
                rows = tuple(("".join(row.itertext()), int(row.get("rowgap", gap)))
                             for row in page.findall(PEF+"row"))
                face = Face(ordinal, local, rows)
                if duplex and local % 2 == 0:
                    result[-1].verso = face
                else:
                    physical += 1
                    result.append(Leaf(volume_number, physical, section_number, layout, face))
    return result


def expected_trace(source, output):
    fields = {"volume": output.volume, "sheet": output.sheet, "section": output.section,
              "source_volume": source.volume, "source_section": source.section,
              "source_sheet": source.sheet, **source.layout}
    for name, face in [("recto", source.recto), ("verso", source.verso)]:
        fields[name+"_page"] = face.page if face else ""
        fields[name+"_section_page"] = face.local if face else ""
        fields[name+"_sha256"] = face.digest() if face else ""
    fields["verso_state"] = ("source-page" if source.verso else
                             "simplex" if source.layout["duplex"] == "false" else "duplex-section-end")
    return {k: str(v) for k, v in fields.items()}


def check_faces(source, output, label):
    if source.layout != output.layout:
        raise ValueError(f"{label}: output section geometry, duplex or rowgap differs from source")
    for side in ("recto", "verso"):
        original, actual = getattr(source, side), getattr(output, side)
        if bool(original) != bool(actual):
            raise ValueError(f"{label} {side}: occupied side / implicit blank mismatch")
        if original and original.rows != actual.rows:
            raise ValueError(f"{label} {side}: braille rows or effective row gaps differ")


def verify(source_tree, output_tree, ledger, budget, requested):
    sources = inspect_sheets(source_tree)
    expected = sources if requested is None else [s for s in sources if s.address() in requested]
    bound = inspect_sheets(output_tree)
    if len(expected) != len(bound):
        raise ValueError(f"finished PEF has {len(bound)} sheets, expected {len(expected)}")
    section_cost = Counter(s.section_address() for s in expected)
    volume_cost = Counter(s.volume for s in bound)
    if budget and max(volume_cost.values()) > budget:
        raise ValueError(f"finished PEF exceeds {budget}-sheet volume limit")
    moved = 0
    previous = None
    with ledger.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        for pair, record in zip_longest(zip(expected, bound), reader):
            if pair is None or record is None:
                raise ValueError("sheet ledger row count differs from finished PEF")
            src, out = pair
            label = f"output v{out.volume}/sheet{out.sheet} (source v{src.volume}/sheet{src.sheet})"
            check_faces(src, out, label)
            fields = expected_trace(src, out)
            if not reader.fieldnames or len(reader.fieldnames) != len(fields) or set(record) != set(fields):
                raise ValueError("sheet ledger columns differ from the EmbossFold crosswalk")
            for k, value in fields.items():
                if record[k] != value:
                    raise ValueError(f"{label}: ledger {k} is {record[k]!r}, expected {value!r}")
            if previous:
                old_src, old_out = previous
                if (old_src.section_address() == src.section_address()) != (old_out.section_address() == out.section_address()):
                    raise ValueError(f"{label}: source section boundary changed")
                size_change = any(src.layout[k] != old_src.layout[k] for k in ("rows", "cols"))
                new_volume = old_out.volume != out.volume
                if size_change and not new_volume:
                    raise ValueError(f"{label}: changed paper dimensions within output volume")
                if requested is not None and new_volume != (old_src.volume != src.volume or size_change):
                    raise ValueError(f"{label}: replacement source volume grouping changed")
                if budget and new_volume and not size_change:
                    if volume_cost[old_out.volume] + section_cost[src.section_address()] <= budget:
                        raise ValueError(f"{label}: previous volume had room for this intact section")
            moved += src.address() != out.address()
            previous = src, out
    sizes = ", ".join(str(n) for n in volume_cost.values())
    return (f"Verified {len(bound)} sheet(s), {sum(1 + bool(s.verso) for s in expected)} source page(s); "
            f"sheets per output volume [{sizes}]; {moved} sheet(s) changed volume-local address.")
