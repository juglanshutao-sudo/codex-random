"""Read PDF number trees and append a verified catalog revision."""
import os
from pathlib import Path
import tempfile

from pypdf import PdfReader, PdfWriter
from pypdf.generic import (ArrayObject, DictionaryObject, NameObject, NumberObject,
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
            writer = PdfWriter(reader, incremental=True)
            writer.root_object[NameObject("/PageLabels")] = export_tree(mapping)
            writer.write(temp)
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
