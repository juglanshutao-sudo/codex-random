"""Read PDF number trees and append a verified catalog revision."""
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import tempfile
import struct

from pypdf import PdfReader
from pypdf.generic import (ArrayObject, ByteStringObject, DecodedStreamObject, DictionaryObject, NameObject, NumberObject,
                           TextStringObject, NullObject)
from labels import FolioError, LabelMap, Section, STYLES

def obj(value):
    return value.get_object() if hasattr(value, "get_object") else value

def dictionary(value, what):
    value = obj(value)
    if not isinstance(value, DictionaryObject):
        raise FolioError(f"{what} must be a PDF dictionary")
    return value

def pdf_integer(value, what):
    value = obj(value)
    if not isinstance(value, NumberObject):
        raise FolioError(f"{what} must be a PDF integer")
    return int(value)

def sections_from_tree(root):
    found, seen = [], set()
    styles = {v: k for k, v in STYLES.items()}

    def visit(ref, depth):
        node = dictionary(ref, "number-tree node")
        if id(node) in seen or depth > 64:
            raise FolioError("cyclic, reused or excessively deep page-label number tree")
        seen.add(id(node))
        before = len(found)
        leaf = "/Nums" in node
        if leaf == ("/Kids" in node):
            raise FolioError("each number-tree node needs either /Nums or /Kids")
        values = obj(node["/Nums" if leaf else "/Kids"])
        if not isinstance(values, ArrayObject) or not values:
            raise FolioError("empty or invalid number-tree array")
        if leaf:
            if len(values) % 2:
                raise FolioError("/Nums must contain key/dictionary pairs")
            for key, value in zip(values[::2], values[1::2]):
                physical = pdf_integer(key, "page index") + 1
                rule = dictionary(value, "page-label value")
                code = obj(rule.get("/S"))
                if (code is not None and not isinstance(code, NameObject)) or code not in styles:
                    raise FolioError(f"unsupported PDF page-label style {code!r}")
                prefix = obj(rule.get("/P", TextStringObject("")))
                if not isinstance(prefix, TextStringObject):
                    raise FolioError("page-label /P must be a Unicode-decodable PDF text string")
                start = pdf_integer(rule.get("/St", NumberObject(1)), "numbering start")
                found.append(Section(physical, styles[code], str(prefix), start if code else 1))
        else:
            for child in values:
                visit(child, depth + 1)
        if "/Limits" in node:
            limits = obj(node["/Limits"])
            if not isinstance(limits, ArrayObject) or len(limits) != 2:
                raise FolioError("invalid number-tree /Limits")
            actual = [found[before].page - 1, found[-1].page - 1]
            if [pdf_integer(v, "/Limits") for v in limits] != actual:
                raise FolioError("number-tree /Limits disagree with contained keys")

    visit(root, 0)
    return found

def pdf_map(reader):
    if reader.is_encrypted:
        raise FolioError("encrypted PDFs require an owner-supplied decrypted copy")
    tree = reader.root_object.get("/PageLabels")
    sections = [Section(1, "decimal")] if tree is None else sections_from_tree(tree)
    return LabelMap(len(reader.pages), sections)

def read_pdf(path):
    with path.open("rb") as stream:
        return pdf_map(PdfReader(stream, strict=True))

def export_tree(label_map):
    pairs = ArrayObject()
    for s in label_map.sections:
        rule = DictionaryObject()
        if s.prefix or s.style == "literal":
            rule[NameObject("/P")] = TextStringObject(s.prefix)
        if s.style != "literal":
            rule[NameObject("/S")] = NameObject(STYLES[s.style])
        if s.start != 1:
            rule[NameObject("/St")] = NumberObject(s.start)
        pairs.extend([NumberObject(s.page - 1), rule])
    return DictionaryObject({NameObject("/Nums"): pairs})

def publish(path, fill):
    """A sibling temp file is verified before exclusive publication."""
    path = Path(path)
    if os.path.lexists(path):
        raise FolioError(f"output already exists: {path}")
    fd, temp_name = tempfile.mkstemp(prefix=".folio-", dir=path.parent)
    os.close(fd)
    temp = Path(temp_name)
    try:
        fill(temp)
        os.link(temp, path)
    finally:
        temp.unlink(missing_ok=True)

def page_refs(reader):
    return [(p.indirect_reference.idnum, p.indirect_reference.generation) for p in reader.pages]

def signed(reader):
    if "/Perms" in reader.root_object:
        return True
    form = obj(reader.root_object.get("/AcroForm"))
    if not isinstance(form, DictionaryObject):
        return False
    pending = [(field, None) for field in obj(form.get("/Fields", []))]
    seen = set()
    while pending:
        ref, parent_type = pending.pop()
        field = dictionary(ref, "form field")
        if id(field) in seen:
            continue
        seen.add(id(field))
        kind = obj(field.get("/FT", parent_type))
        value = obj(field.get("/V"))
        if kind == "/Sig" and value is not None and not isinstance(value, NullObject):
            return True
        pending.extend((kid, kind) for kid in obj(field.get("/Kids", [])))
    return False

def append_catalog(stream, reader, mapping, output):
    """Replace the catalog only. A new xref stream is used for complex histories."""
    stream.seek(reader._startxref)
    previous_is_stream = stream.read(4) != b"xref"
    stream.seek(0, os.SEEK_END)
    # A fresh plain table can safely carry an empty free list. For all other
    # inputs use a self-indexed stream; unmentioned entries inherit the prior
    # free chain and compressed-object references unchanged.
    use_stream = (previous_is_stream or "/Prev" in reader.trailer or
                  stream.tell() >= 10**10 - 1 or "/XRefStm" in reader.trailer or
                  any(in_free_list for num, in_free_list in reader.xref_free_entry.get(65535, {}).items()
                      if num != 0))
    catalog = DictionaryObject(reader.root_object)
    if use_stream and reader.pdf_header < "%PDF-1.5" and catalog.get("/Version", "/1.0") < "/1.5":
        catalog[NameObject("/Version")] = NameObject("/1.5")
    ref = reader.trailer.raw_get("/Root")
    catalog[NameObject("/PageLabels")] = export_tree(mapping)
    body = BytesIO()
    body.write(f"{ref.idnum} {ref.generation} obj\n".encode("ascii"))
    catalog.write_to_stream(body)
    body.write(b"\nendobj\n")
    revision = body.getvalue()
    digest = sha256()
    stream.seek(0)
    with output.open("wb") as dest:
        while chunk := stream.read(1 << 20):
            digest.update(chunk)
            dest.write(chunk)
        dest.write(b"\n")  # The previous EOF marker might not have a final newline.
        catalog_offset = dest.tell()
        dest.write(revision)
        xref_offset = dest.tell()
        # The previous startxref may itself address a PDF 1.5 xref stream.
        trailer = DictionaryObject({NameObject("/Root"): ref,
                                    NameObject("/Size"): reader.trailer.raw_get("/Size"),
                                    NameObject("/Prev"): NumberObject(reader._startxref)})
        if "/Info" in reader.trailer:
            trailer[NameObject("/Info")] = reader.trailer.raw_get("/Info")
        if "/ID" in reader.trailer:
            ids = reader.trailer["/ID"]
            if not isinstance(ids, ArrayObject) or len(ids) != 2:
                raise FolioError("invalid PDF trailer ID pair")
            first_id = obj(ids[0])
            if not isinstance(first_id, (TextStringObject, ByteStringObject)):
                raise FolioError("invalid permanent PDF file identifier")
            digest.update(revision)
            trailer[NameObject("/ID")] = ArrayObject([
                ByteStringObject(first_id.original_bytes),
                ByteStringObject(digest.digest()[:16])])
        if use_stream:
            xr_id = pdf_integer(reader.trailer["/Size"], "trailer size")
            if xr_id <= ref.idnum:
                raise FolioError("PDF trailer size does not cover its catalog")
            xr = DecodedStreamObject()
            xr.update(trailer)
            xr[NameObject("/Type")] = NameObject("/XRef")
            xr[NameObject("/Size")] = NumberObject(xr_id + 1)
            xr[NameObject("/Index")] = ArrayObject(map(NumberObject, [ref.idnum, 1, xr_id, 1]))
            xr[NameObject("/W")] = ArrayObject(map(NumberObject, [1, 8, 2]))
            xr.set_data(struct.pack(">BQHBQH", 1, catalog_offset, ref.generation, 1, xref_offset, 0))
            dest.write(f"{xr_id} 0 obj\n".encode("ascii"))
            xr.write_to_stream(dest)
            dest.write(b"\nendobj")
        else:
            dest.write(b"xref\n0 1\n0000000000 65535 f \n")
            dest.write(f"{ref.idnum} 1\n{catalog_offset:010} {ref.generation:05} n \n".encode("ascii"))
            dest.write(b"trailer\n")
            trailer.write_to_stream(dest)
        dest.write(f"\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii"))


def apply_map(source, mapping, target):
    def create(temp):
        with source.open("rb") as stream:
            reader = PdfReader(stream, strict=True)
            if reader.is_encrypted:
                raise FolioError("encrypted PDFs require an owner-supplied decrypted copy")
            if signed(reader):
                raise FolioError("signed/certified PDF: obtain an unsigned working copy")
            if len(reader.pages) != mapping.pages:
                raise FolioError(f"page count differs: PDF {len(reader.pages)}, map {mapping.pages}")
            original_refs = page_refs(reader)
            append_catalog(stream, reader, mapping, temp)
            stream.seek(0)
            with temp.open("rb") as saved:
                while chunk := stream.read(1 << 20):
                    if saved.read(len(chunk)) != chunk:
                        raise FolioError("incremental verification failed: source bytes changed")
                saved.seek(0)
                reopened = PdfReader(saved, strict=True)
                if page_refs(reopened) != original_refs or pdf_map(reopened).record() != mapping.record():
                    raise FolioError("saved PDF page tree or page-label verification failed")
    publish(target, create)
