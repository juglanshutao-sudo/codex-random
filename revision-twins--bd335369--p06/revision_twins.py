"""Export both readings of a DOCX with text-run tracked changes."""
import argparse
import json
import os
from pathlib import Path
import posixpath
from tempfile import TemporaryDirectory
from xml.dom import Node, minidom
from xml.parsers.expat import ExpatError
from zipfile import ZipFile, BadZipFile

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W14 = "http://schemas.microsoft.com/office/word/2010/wordml"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
WTYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml."
XMLNS = "http://www.w3.org/2000/xmlns/"
CONTENT = "[Content_Types].xml"


class InputError(ValueError):
    pass


def elements(node):
    return (el for el in node.childNodes if el.nodeType == Node.ELEMENT_NODE)


def is_word(node, *names):
    return node.namespaceURI == W and node.localName in names


def location(el):
    steps = []
    while el.nodeType == Node.ELEMENT_NODE:
        number = 1
        sibling = el.previousSibling
        while sibling is not None:
            if sibling.namespaceURI == el.namespaceURI and sibling.localName == el.localName:
                number += 1
            sibling = sibling.previousSibling
        steps.append(f"{el.tagName}[{number}]")
        el = el.parentNode
    return "/" + "/".join(reversed(steps))


def parse(data, part):
    try:
        document = minidom.parseString(data)
    except ExpatError as exc:
        raise InputError(f"{part}: {exc}") from exc
    if document.doctype:
        raise InputError(f"{part}: DOCTYPE is outside the supported XML profile")
    return document


def read_package(z):
    members = z.infolist()
    if len({i.filename for i in members}) != len(members):
        raise InputError("DOCX archive contains duplicate part names")
    if sum(i.file_size for i in members) > 128 * 1024**2 or len(members) > 16384:
        raise InputError("DOCX archive exceeds 128 MiB expanded or 16384 members")
    data = {i.filename: z.read(i) for i in members if not i.is_dir()}
    if CONTENT not in data or "_rels/.rels" not in data:
        raise InputError("Missing OPC content types or package relationships")
    types = parse(data[CONTENT], CONTENT)
    defaults = {n.getAttribute("Extension").lower(): n.getAttribute("ContentType")
                for n in types.getElementsByTagNameNS(CT, "Default")}
    overrides = {n.getAttribute("PartName").lstrip("/"): n.getAttribute("ContentType")
                 for n in types.getElementsByTagNameNS(CT, "Override")}
    mime = {p: overrides.get(p, defaults.get(p.rsplit(".", 1)[-1].lower(), "")) for p in data}
    if any("digital-signature" in v or "macroEnabled" in v for v in mime.values()):
        raise InputError("Signed or macro-enabled packages are outside the supported profile")
    return data, mime


def related(data, origin):
    if origin:
        dirname, name = posixpath.split(origin)
        part = posixpath.join(dirname, "_rels", name + ".rels")
    else:
        part = "_rels/.rels"
    if part not in data:
        return []
    doc = parse(data[part], part)
    links = []
    for rel in doc.getElementsByTagNameNS(PKG, "Relationship"):
        if rel.getAttribute("TargetMode") == "External":
            continue
        target = rel.getAttribute("Target")
        path = posixpath.normpath(posixpath.join(posixpath.dirname(origin), target)).lstrip("/")
        links.append((rel.getAttribute("Type"), path))
    return links


def story_parts(data, mime):
    main = [p for kind, p in related(data, "") if kind == R + "officeDocument"]
    if len(main) != 1 or mime.get(main[0]) != WTYPE + "document.main+xml":
        raise InputError("A single Transitional DOCX main document is required")
    stories = {main[0]: "document"}
    for kind, target in related(data, main[0]):
        for role, root in (("header", "hdr"), ("footer", "ftr")):
            if kind == R + role:
                if mime.get(target) != WTYPE + role + "+xml":
                    raise InputError(f"Missing or invalid {role} part: {target}")
                stories[target] = root
    return stories


def revision_marker(el):
    name = el.localName
    if el.namespaceURI == W14:
        return "conflict" in name.lower() and ("ins" in name.lower() or "del" in name.lower())
    if el.namespaceURI != W:
        return False
    return (name.endswith("Change") or name.startswith(("moveFrom", "moveTo"))
            or name in {"cellIns", "cellDel", "cellMerge", "delInstrText"}
            or (name.startswith("customXml") and ("RangeStart" in name or "RangeEnd" in name)))


def find_paragraph(mark, root):
    node = mark.parentNode
    if is_word(node, "hyperlink"):
        node = node.parentNode
    if not is_word(node, "p"):
        return None
    paragraph = node
    node = paragraph.parentNode
    while is_word(node, "tc"):
        if not is_word(node.parentNode, "tr") or not is_word(node.parentNode.parentNode, "tbl"):
            return None
        node = node.parentNode.parentNode.parentNode
    if is_word(root, "document"):
        return paragraph if is_word(node, "body") and node.parentNode is root else None
    return paragraph if node is root else None


def run_content(mark):
    """Validate text-only run payloads and return the indexed reading."""
    text_name = "t" if is_word(mark, "ins") else "delText"
    pieces = []
    runs = list(elements(mark))
    if not runs:
        raise InputError("empty revision or structural mark")
    for run in runs:
        if not is_word(run, "r"):
            raise InputError(f"expected a text run, found {run.tagName}")
        for el in elements(run):
            if is_word(el, text_name):
                if list(elements(el)):
                    raise InputError("unexpected children in text node")
                pieces.append("".join(c.data for c in el.childNodes
                                      if c.nodeType in (Node.TEXT_NODE, Node.CDATA_SECTION_NODE)))
            elif is_word(el, "tab", "br", "cr"):
                if is_word(el, "br") and el.getAttributeNS(W, "type") not in ("", "textWrapping"):
                    raise InputError("page or column break inside a revision")
                pieces.append("\t" if is_word(el, "tab") else "\n")
            elif not is_word(el, "rPr"):
                raise InputError(f"unsupported run content {el.tagName}")
    return "".join(pieces)


def inspect(part, doc, role):
    root = doc.documentElement
    if role and not is_word(root, role):
        raise InputError(f"{part}: expected Transitional w:{role} root")
    paragraphs = {p: i for i, p in enumerate(doc.getElementsByTagNameNS(W, "p"), start=1)}
    edits = []
    for el in doc.getElementsByTagName("*"):
        try:
            if is_word(el, "ins", "del"):
                paragraph = find_paragraph(el, root) if role else None
                if paragraph is None:
                    raise InputError("revision outside supported paragraph text")
                text = run_content(el)
                edits.append({"part": part, "paragraph": paragraphs[paragraph],
                              "path": location(el), "type": el.localName,
                              "id": el.getAttributeNS(W, "id"), "author": el.getAttributeNS(W, "author"),
                              "date": el.getAttributeNS(W, "date") or None, "text": text})
            elif is_word(el, "delText"):
                if not (is_word(el.parentNode, "r") and is_word(el.parentNode.parentNode, "del")):
                    raise InputError("deleted text outside a supported deletion")
            elif revision_marker(el):
                raise InputError("unsupported revision marker")
            elif is_word(el, "altChunk", "subDoc"):
                raise InputError("external or alternate story content is outside the profile")
            elif is_word(el, "documentProtection") and el.getAttributeNS(W, "enforcement") in ("1", "true", "on"):
                raise InputError("document protection is enforced")
        except InputError as exc:
            raise InputError(f"{part} {location(el)}: {exc}") from exc
    return edits


def project(dom, accept):
    doc = dom.cloneNode(True)
    marks = [e for e in doc.getElementsByTagName("*") if is_word(e, "ins", "del")]
    for mark in marks:
        parent = mark.parentNode
        if is_word(mark, "ins") == accept:
            for el in mark.getElementsByTagNameNS(W, "delText"):
                qname = (el.prefix + ":" if el.prefix else "") + "t"
                doc.renameNode(el, W, qname)
            for run in list(elements(mark)):
                for attr in mark.attributes.values():
                    if attr.namespaceURI == XMLNS and not run.hasAttribute(attr.name):
                        run.setAttributeNS(XMLNS, attr.name, attr.value)
                parent.insertBefore(run, mark)
        parent.removeChild(mark)
    return doc.toxml(encoding="utf-8")


def write_docx(destination, source, data, edited):
    with ZipFile(destination, "w") as out:
        out.comment = source.comment
        for info in source.infolist():
            out.writestr(info, edited.get(info.filename, data.get(info.filename, b"")))


def export(source, output):
    source, output = Path(source), Path(output)
    if output.exists() or output.is_symlink():
        raise InputError(f"Output already exists: {output}")
    index = []
    with ZipFile(source) as archive:
        data, mime = read_package(archive)
        stories = story_parts(data, mime)
        accept, reject = {}, {}
        for part, payload in data.items():
            if not (part in stories or part.endswith((".xml", ".rels", ".vml")) or mime[part].endswith("+xml")
                    or mime[part] in ("text/xml", "application/xml")):
                continue
            dom = parse(payload, part)
            edits = inspect(part, dom, stories.get(part))
            if edits:
                index.extend(edits)
                accept[part] = project(dom, True)
                reject[part] = project(dom, False)
            dom.unlink()
        with TemporaryDirectory(dir=output.parent, prefix=".revision-twins-") as temp:
            stage = Path(temp) / "delivery"
            stage.mkdir()
            write_docx(stage / "accepted.docx", archive, data, accept)
            write_docx(stage / "rejected.docx", archive, data, reject)
            record = {"source": source.name, "revision_count": len(index), "changes": index}
            (stage / "changes.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                                                 encoding="utf-8")
            os.rename(stage, output)
    return len(index)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="input Transitional DOCX")
    parser.add_argument("output", type=Path, help="new output directory under an existing parent")
    args = parser.parse_args()
    try:
        count = export(args.source, args.output)
    except (InputError, BadZipFile, OSError, RuntimeError, NotImplementedError) as exc:
        parser.exit(2, f"revision-twins: {exc}\n")
    print(f"{count} tracked changes → {args.output}")


if __name__ == "__main__":
    main()
