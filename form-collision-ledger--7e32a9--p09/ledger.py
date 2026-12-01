"""Preflight and verify a namespace-preserving PDF AcroForm merge."""

import argparse
from collections import defaultdict
from itertools import accumulate
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile

from pypdf import PdfReader, PdfWriter
from pypdf.errors import PyPdfError
from pypdf.generic import (
    BooleanObject, ByteStringObject, ContentStream, DecodedStreamObject,
    DictionaryObject, NameObject, StreamObject,
)


def identity(obj):
    ref = getattr(obj, "indirect_reference", None)
    return (ref.idnum, ref.generation) if ref is not None else id(obj)


def value_record(value):
    """Compare actual PDF scalar types and array values across serialization."""
    if isinstance(value, ByteStringObject):
        return {"bytes_hex": value.hex()}
    if isinstance(value, NameObject):
        return {"name": str(value)}
    if isinstance(value, list):
        return [value_record(entry.get_object()) for entry in value]
    if value is None or isinstance(value, (str, int, float)):
        return value
    raise ValueError(f"unsupported PDF field value type: {type(value).__name__}")


def font_resources(reader):
    form = reader.root_object.get("/AcroForm")
    if form is None:
        return {}
    resources = form.get_object().get("/DR")
    if resources is None:
        return {}
    fonts = resources.get_object().get("/Font")
    if fonts is None:
        return {}
    return {str(key): value.get_object() for key, value in fonts.get_object().items()}


def resource_fingerprint(obj, active=frozenset()):
    """Compare font/appearance structures independently of PDF object IDs."""
    obj = obj.get_object()
    key = identity(obj)
    if key in active:
        raise ValueError("font or widget resource contains a cycle")
    active = active | {key}
    if isinstance(obj, dict):
        entries = [
            (str(key), resource_fingerprint(value, active))
            for key, value in sorted(obj.items())
            if not isinstance(obj, StreamObject) or key != "/Length"
        ]
        if isinstance(obj, StreamObject):
            entries.append(("decoded_stream_sha256", sha256(obj.get_data()).hexdigest()))
        return type(obj).__name__, entries
    if isinstance(obj, list):
        return type(obj).__name__, [resource_fingerprint(item, active) for item in obj]
    return type(obj).__name__, str(obj)


def appearance_fonts(raw, reader, available):
    if raw is None:
        return []
    if not isinstance(raw, (str, bytes)):
        raise ValueError("default appearance must be a PDF string")
    stream = DecodedStreamObject()
    stream.set_data(raw.original_bytes if hasattr(raw, "original_bytes") else bytes(raw))
    fonts = set()
    for operands, operator in ContentStream(stream, reader).operations:
        if operator != b"Tf":
            continue
        if len(operands) != 2 or not isinstance(operands[0], NameObject):
            raise ValueError("malformed font selection in default appearance")
        alias = str(operands[0])
        if alias not in available:
            raise ValueError(f"default appearance references missing font {alias}")
        fonts.add(alias)
    return sorted(fonts)


def merge_fonts(readers):
    union = {}
    for reader in readers:
        for alias, font in font_resources(reader).items():
            if alias in union and resource_fingerprint(font) != resource_fingerprint(union[alias]):
                raise ValueError(f"font alias conflict {alias}")
            union.setdefault(alias, font)
    return union


def inventory(reader):
    if reader.is_encrypted:
        raise ValueError("encrypted input is unsupported")
    form = reader.root_object.get("/AcroForm")
    trees = [] if form is None else form.get_object().get("/Fields", [])
    if form is not None and "/XFA" in form.get_object():
        raise ValueError("XFA forms are unsupported")

    form_default = None if form is None else form.get_object().get("/DA")
    available_fonts = font_resources(reader)
    if form_default is not None:
        appearance_fonts(form_default.get_object(), reader, available_fonts)

    fields = {}
    field_defaults = {}
    widget_owners = {}
    visited = set()

    def walk(ref, names, inherited):
        obj = ref.get_object()
        key = identity(obj)
        if key in visited:
            raise ValueError("field tree contains a cycle or reuses a field node")
        visited.add(key)
        attribute = obj.get("/T")
        if not isinstance(attribute, str) or not attribute or "." in attribute:
            raise ValueError("field tree contains an invalid or missing partial name")
        names = (*names, attribute)
        full_name = ".".join(names)
        props = inherited | {
            field_key: obj[field_key] for field_key in ("/FT", "/V", "/DV", "/Ff", "/DA") if field_key in obj
        }
        field_children = []
        widgets = []
        for childref in obj.get("/Kids", []):
            child = childref.get_object()
            if child.get("/Subtype") == "/Widget" and "/T" not in child:
                widgets.append(child)
            else:
                field_children.append(childref)
        if obj.get("/Subtype") == "/Widget":
            widgets.append(obj)
        if field_children:
            if widgets:
                raise ValueError(f"{full_name!r} mixes widget and field children")
            for child in field_children:
                walk(child, names, props)
            return
        if full_name in fields:
            raise ValueError(f"ambiguous duplicate field within a source: {full_name!r}")
        if props.get("/FT") == "/Sig":
            raise ValueError(f"digital signature field unsupported: {full_name!r}")
        if props.get("/FT") not in ("/Btn", "/Tx", "/Ch"):
            raise ValueError(f"unsupported field type for {full_name!r}")
        field_default = props.get("/DA")
        field_defaults[full_name] = field_default
        fields[full_name] = {
            "name": full_name,
            "type": str(props.get("/FT")),
            "value": value_record(props.get("/V")),
            "default": value_record(props.get("/DV")),
            "flags": int(props.get("/Ff", 0)),
            "default_appearance_fonts": appearance_fonts(field_default, reader, available_fonts),
            "widgets": [],
        }
        for widget in widgets:
            wid = identity(widget)
            if wid in widget_owners:
                raise ValueError("widget has more than one field owner")
            widget_owners[wid] = full_name

    for ref in trees:
        walk(ref, (), {"/DA": form_default.get_object()} if form_default is not None else {})
    used_widgets = set()
    for index, page in enumerate(reader.pages, 1):
        annotations = page.get("/Annots")
        if annotations is None:
            continue
        for ref in annotations.get_object():
            widget = ref.get_object()
            if widget.get("/Subtype") != "/Widget":
                continue
            key = identity(widget)
            if key not in widget_owners:
                raise ValueError(f"orphan widget on page {index}")
            used_widgets.add(key)
            appearance = widget.get("/AP")
            owner = widget_owners[key]
            widget_default = widget.get("/DA", field_defaults[owner])
            fields[owner]["widgets"].append({
                "page": index,
                "rect": [float(coord) for coord in widget.get("/Rect", [])],
                "appearance_state": value_record(widget.get("/AS")),
                "default_appearance_fonts": appearance_fonts(
                    widget_default.get_object() if widget_default is not None else None,
                    reader, available_fonts,
                ),
                "has_normal_appearance": appearance is not None and "/N" in appearance.get_object(),
                "appearance_sha256": None if appearance is None else sha256(
                    json.dumps(resource_fingerprint(appearance), ensure_ascii=True).encode("ascii")
                ).hexdigest(),
            })
    if used_widgets != widget_owners.keys():
        raise ValueError("form tree contains a widget absent from all pages")
    return list(fields.values())


def load_sources(paths):
    readers = []
    reports = []
    appearances = defaultdict(list)
    for index, path in enumerate(paths, 1):
        reader = PdfReader(path)
        try:
            fields = inventory(reader)
        except ValueError as err:
            raise ValueError(f"{path}: {err}") from err
        namespace = f"doc{index}"
        reports.append({
            "source": str(path),
            "namespace": namespace,
            "page_count": len(reader.pages),
            "fields": fields,
        })
        readers.append(reader)
        for field in fields:
            appearances[field["name"]].append(namespace)
    return readers, {
        "schema_version": 1,
        "sources": reports,
        "collisions": {name: items for name, items in appearances.items() if len(items) > 1},
    }


def expected_inventory(reports):
    offsets = accumulate((report["page_count"] for report in reports), initial=0)
    expected = {}
    for report, offset in zip(reports, offsets):
        for field in report["fields"]:
            name = report["namespace"] + "." + field["name"]
            widgets = [dict(widget, page=widget["page"] + offset) for widget in field["widgets"]]
            expected[name] = dict(field, name=name, widgets=widgets)
    return expected


def merge(readers, report, output):
    expected = expected_inventory(report["sources"])
    fonts = merge_fonts(readers)
    writer = PdfWriter()
    needs_appearances = False
    for reader, source in zip(readers, report["sources"], strict=True):
        if source["fields"]:
            form = reader.root_object["/AcroForm"]
            form_default = form.get("/DA")
            flag = form.get("/NeedAppearances")
            if flag is not None:
                flag = flag.get_object()
                if not isinstance(flag, BooleanObject):
                    raise ValueError("/NeedAppearances must be a PDF boolean")
                needs_appearances |= flag.value
            group = reader.add_form_topname(source["namespace"])
            if form_default is not None:
                group[NameObject("/DA")] = form_default.get_object()
        writer.append(reader)
    merged_form = writer.root_object.get("/AcroForm")
    if merged_form is not None:
        merged_form = merged_form.get_object()
        merged_form.pop("/DA", None)
        merged_form[NameObject("/NeedAppearances")] = BooleanObject(needs_appearances)
        if fonts:
            resources = merged_form.get("/DR", DictionaryObject()).get_object()
            resources[NameObject("/Font")] = DictionaryObject(
                {NameObject(alias): obj.clone(writer) for alias, obj in fonts.items()}
            )
            merged_form[NameObject("/DR")] = resources
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".form-ledger-", delete=False) as stream:
            temp_path = Path(stream.name)
            writer.write(stream)
        result = PdfReader(temp_path)
        actual = {field["name"]: field for field in inventory(result)}
        output_form = result.root_object.get("/AcroForm")
        if output_form is not None and output_form.get_object()["/NeedAppearances"].value != needs_appearances:
            raise ValueError("reopened PDF /NeedAppearances differs from the source policy")
        output_fonts = font_resources(result)
        if output_fonts.keys() != fonts.keys() or any(
            resource_fingerprint(output_fonts[alias]) != resource_fingerprint(font)
            for alias, font in fonts.items()
        ):
            raise ValueError("reopened PDF font resources differ from the source union")
        if len(result.pages) != sum(item["page_count"] for item in report["sources"]):
            raise ValueError("reopened PDF has an unexpected page count")
        if actual != expected:
            mismatch = sorted(name for name in actual.keys() | expected.keys() if actual.get(name) != expected.get(name))
            raise ValueError(f"reopened PDF field/widget mismatch: {', '.join(mismatch)}")
        os.link(temp_path, output)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
    report["output"] = str(output)
    report["fields_verified"] = len(actual)
    report["widgets_verified"] = sum(len(field["widgets"]) for field in actual.values())
    report["output_fields"] = list(actual.values())
    report["font_aliases_verified"] = sorted(fonts)


def cli(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    for command in ("audit", "merge"):
        sub = subcommands.add_parser(command)
        sub.add_argument("sources", nargs="+", type=Path)
        if command == "merge":
            sub.add_argument("-o", "--output", required=True, type=Path)
    args = parser.parse_args(argv)
    if len(args.sources) < 2:
        parser.error("provide at least two source PDFs")
    try:
        if args.command == "merge" and args.output.exists():
            raise ValueError(f"output already exists: {args.output}")
        readers, report = load_sources(args.sources)
        if args.command == "merge":
            merge(readers, report, args.output)
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    except (OSError, PyPdfError, ValueError, RecursionError, TypeError, KeyError) as err:
        print(f"ledger: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(cli())
