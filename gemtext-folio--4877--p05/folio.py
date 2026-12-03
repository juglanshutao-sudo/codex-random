"""Gemtext Folio — offline capsule publisher. Requires Python 3.10 or newer."""
import argparse
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile
import unicodedata
from xml.etree import ElementTree as ET
from urllib.parse import quote, urlsplit
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from capsule_links import FolioError, Target, read_origin, resolve

XHTML = "http://www.w3.org/1999/xhtml"
EPUB = "http://www.idpf.org/2007/ops"
OPF = "http://www.idpf.org/2007/opf"
DC = "http://purl.org/dc/elements/1.1/"
CONTAINER = "urn:oasis:names:tc:opendocument:xmlns:container"
CSS = b"""body { margin: 4%; line-height: 1.45; }
p { margin: 0; } .gap { height: 1em; }
h1, h2, h3 { line-height: 1.2; break-after: avoid; }
figure { margin: 1em 0; } figcaption { font-style: italic; }
pre { white-space: pre; overflow-x: auto; } nav li { margin: .3em 0; }
"""
BAD_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def element(parent, tag, value=None, **attributes):
    node = ET.SubElement(parent, tag, attributes)
    node.text = value
    return node


def xml(root):
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def document(title, language):
    root = ET.Element("html", {"xmlns": XHTML, "xmlns:epub": EPUB, "lang": language, "xml:lang": language})
    head = element(root, "head")
    element(head, "title", title)
    element(head, "link", rel="stylesheet", href="book.css", type="text/css")
    return root, element(root, "body")


@dataclass
class Chapter:
    path: str
    output: str
    title: str = ""
    blocks: list = field(default_factory=list)
    headings: list = field(default_factory=list)
    anchors: set = field(default_factory=set)


def identifier(text, used):
    words = unicodedata.normalize("NFC", text.casefold())
    base = re.sub(r"[^\w]+", "-", words).strip("-") or "section"
    name = base
    suffix = 2
    while name in used:
        name = f"{base}-{suffix}"
        suffix += 1
    used.add(name)
    return name


def parse_chapter(path, output, source):
    chap = Chapter(path, output)
    pre = None
    # Split explicitly: other Unicode line separators are printable source characters.
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines[-1] == "":
        lines.pop()
    for number, line in enumerate(lines, start=1):
        if BAD_XML.search(line):
            raise FolioError(f"{path}:{number}: character cannot appear in XHTML")
        if line.startswith("```"):
            if pre is None:
                pre = []
                chap.blocks.append(("pre", number, (line[3:].strip(), pre)))
            else:
                pre = None
            continue
        if pre is not None:
            pre.append(line)
        elif line.startswith("#"):
            match = re.match(r"(#{1,3})(.*)", line)
            level = len(match[1])
            title = match[2].strip() or "§"
            anchor = identifier(title, chap.anchors)
            chap.headings.append((level, title, anchor))
            chap.blocks.append(("heading", number, chap.headings[-1]))
            if not chap.title:
                chap.title = title
        elif line.startswith("=>"):
            match = re.fullmatch(r"=>[ \t]*([^ \t]+)(?:[ \t]+(.*?))?[ \t]*", line)
            if not match:
                raise FolioError(f"{path}:{number}: link has no URL")
            chap.blocks.append(("link", number, (match[1], match[2] or match[1])))
        elif line.startswith("* "):
            chap.blocks.append(("list", number, line[2:]))
        elif line.startswith(">"):
            chap.blocks.append(("quote", number, line[1:].lstrip(" \t")))
        else:
            chap.blocks.append(("text", number, line))
    chap.title = chap.title or PurePosixPath(path).stem
    return chap


def chapter_doc(chap, language, origin, catalog, link_entries=None):
    root, body = document(chap.title, language)
    main = element(body, "main")
    if not chap.headings:
        element(main, "h1", chap.title)
    previous = None
    group = None
    for kind, number, value in chap.blocks:
        if kind == "heading":
            level, text, anchor = value
            element(main, f"h{level}", text, id=anchor)
        elif kind == "pre":
            caption, lines = value
            parent = main
            if caption:
                parent = element(main, "figure")
                element(parent, "figcaption", caption)
            element(parent, "pre", "\n".join(lines))
        elif kind in {"list", "quote"}:
            if previous != kind:
                group = element(main, "ul" if kind == "list" else "blockquote")
            element(group, "li" if kind == "list" else "p", value)
        elif kind == "link":
            url, label = value
            try:
                href = resolve(url, chap.path, origin, catalog)
            except FolioError as error:
                raise FolioError(f"{chap.path}:{number}: {error} ({url!r})") from error
            if link_entries is not None:
                link_entries.append({"source": chap.path, "line": number, "label": label,
                                     "original": url, "resolved": href,
                                     "external": bool(urlsplit(href).scheme)})
            element(element(main, "p"), "a", label, href=href)
        elif value:
            element(main, "p", value)
        else:
            element(main, "div", **{"class": "gap", "aria-hidden": "true"})
        previous = kind
    return xml(root)


def nav_doc(chapters, meta):
    label = meta.get("contents_label", "Contents")
    root, body = document(label, meta["language"])
    nav = element(body, "nav", **{"epub:type": "toc", "role": "doc-toc", "aria-labelledby": "contents"})
    element(nav, "h1", label, id="contents")
    toc = element(nav, "ol")
    for chap in chapters:
        entry = element(toc, "li")
        element(entry, "a", chap.title, href=chap.output)
        stack = [(0, entry)]
        for i, (level, title, anchor) in enumerate(chap.headings):
            if i == 0 and level == 1:
                continue
            while stack[-1][0] >= level:
                stack.pop()
            parent_entry = stack[-1][1]
            group = parent_entry.find("ol")
            if group is None:
                group = element(parent_entry, "ol")
            item = element(group, "li")
            element(item, "a", title, href=f"{chap.output}#{quote(anchor)}")
            stack.append((level, item))
    return xml(root)


def package(chapters, meta, book_id):
    root = ET.Element("package", {"xmlns": OPF, "xmlns:dc": DC, "version": "3.0", "unique-identifier": "book"})
    metadata = element(root, "metadata")
    element(metadata, "dc:identifier", "urn:sha256:" + book_id, id="book")
    for key in ("title", "language"):
        element(metadata, "dc:" + key, meta[key])
    if "author" in meta:
        element(metadata, "dc:creator", meta["author"])
    element(metadata, "meta", meta["modified"], property="dcterms:modified")
    manifest = element(root, "manifest")
    element(manifest, "item", id="toc", href="nav.xhtml", properties="nav", **{"media-type": "application/xhtml+xml"})
    element(manifest, "item", id="css", href="book.css", **{"media-type": "text/css"})
    spine = element(root, "spine")
    for i, chap in enumerate(chapters, 1):
        key = f"c{i}"
        element(manifest, "item", id=key, href=chap.output, **{"media-type": "application/xhtml+xml"})
        element(spine, "itemref", idref=key)
    return xml(root)


def read_utf8(path, label):
    try:
        if not path.is_file():
            raise FolioError(f"{label}: expected a readable regular file")
        data = path.read_bytes()
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        line = data[:error.start].count(b"\n") + 1
        raise FolioError(f"{label}:{line}: invalid UTF-8") from error
    except OSError as error:
        raise FolioError(f"{label}: {error.strerror}") from error


def manifest_info(path):
    name = path.name
    def unique_fields(pairs):
        result = {}
        for field, value in pairs:
            if field in result:
                raise FolioError(f"{name}: duplicate manifest field {field!r}")
            result[field] = value
        return result
    try:
        obj = json.loads(read_utf8(path, name), object_pairs_hook=unique_fields)
    except json.JSONDecodeError as error:
        raise FolioError(f"{name}:{error.lineno}: {error.msg}") from error
    if not isinstance(obj, dict):
        raise FolioError(f"{name}: manifest must be a JSON object")
    for key in ("title", "language", "origin", "modified", "root", "contents_label", "author"):
        if key in {"root", "contents_label", "author"} and key not in obj:
            continue
        val = obj.get(key)
        if not isinstance(val, str) or not val.strip() or BAD_XML.search(val):
            raise FolioError(f"{name}: {key} must be non-empty XML-compatible text")
    if not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", obj["language"]):
        raise FolioError(f"{name}: invalid language tag")
    try:
        stamp = datetime.strptime(obj["modified"], "%Y-%m-%dT%H:%M:%SZ")
        if stamp.isoformat(timespec="seconds") + "Z" != obj["modified"]:
            raise ValueError()
    except ValueError as error:
        raise FolioError(f"{name}: modified must be a UTC date like 2026-01-01T00:00:00Z") from error
    paths = obj.get("chapters")
    if not isinstance(paths, list) or not paths:
        raise FolioError(f"{name}: chapters must be a non-empty ordered list of paths")
    root = (path.parent / obj.get("root", ".")).resolve()
    if not root.is_dir() or not root.is_relative_to(path.parent.resolve()):
        raise FolioError(f"{name}: root must be a directory within the manifest's directory")
    return obj, root


def prepare(manifest_path, link_entries=None):
    meta, root = manifest_info(manifest_path)
    try:
        origin = read_origin(meta["origin"])
    except FolioError as error:
        raise FolioError(f"{manifest_path.name}: {error}") from error
    chapters = []
    catalog = {}
    for i, path in enumerate(meta["chapters"], 1):
        if (not isinstance(path, str) or not path.endswith(".gmi") or "\\" in path
                or BAD_XML.search(path) or any(p in {"", ".", ".."} for p in path.split("/"))):
            raise FolioError(f"{manifest_path.name}: chapters[{i-1}] must be a relative .gmi path")
        if path in catalog:
            raise FolioError(f"{manifest_path.name}: duplicate chapter {path!r}")
        local = (root / path).resolve()
        if not local.is_relative_to(root):
            raise FolioError(f"{path}: file is outside the capsule root")
        chap = parse_chapter(path, f"chapter-{i:03d}.xhtml", read_utf8(local, path))
        chapters.append(chap)
        catalog[path] = Target(chap.output, chap.anchors)

    resources = {"nav.xhtml": nav_doc(chapters, meta), "book.css": CSS}
    for chapter in chapters:
        resources[chapter.output] = chapter_doc(chapter, meta["language"], origin, catalog, link_entries)
    digest = hashlib.sha256()
    digest.update(json.dumps(meta, ensure_ascii=False, sort_keys=True).encode())
    for body in resources.values():
        digest.update(hashlib.sha256(body).digest())
    resources["package.opf"] = package(chapters, meta, digest.hexdigest())
    container = ET.Element("container", {"xmlns": CONTAINER, "version": "1.0"})
    element(element(container, "rootfiles"), "rootfile", **{"full-path": "EPUB/package.opf", "media-type": "application/oebps-package+xml"})
    files = {"mimetype": b"application/epub+zip", "META-INF/container.xml": xml(container)}
    files.update({"EPUB/" + k: v for k, v in resources.items()})
    return chapters, files


def write_epub(files, output):
    if output.suffix.lower() != ".epub":
        raise FolioError("output must have an .epub extension")
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".folio-", delete=False) as handle:
            temp = Path(handle.name)
            with ZipFile(handle, "w") as archive:
                for key, body in files.items():
                    info = ZipInfo(key, date_time=(1980, 1, 1, 0, 0, 0))
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    info.compress_type = ZIP_STORED if key == "mimetype" else ZIP_DEFLATED
                    archive.writestr(info, body)
        os.replace(temp, output)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for key in ("check", "build", "links"):
        help_text = {"check":"validate the capsule", "build":"publish the EPUB", "links":"export source-to-EPUB link witnesses"}
        action = actions.add_parser(key, help=help_text[key])
        action.add_argument("manifest", type=Path)
        if key == "build":
            action.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        link_entries = [] if args.action == "links" else None
        chapters, files = prepare(args.manifest, link_entries)
        if args.action == "links":
            print(json.dumps(link_entries, indent=2, ensure_ascii=False))
            return 0
        if args.action == "build":
            if args.output.resolve() == args.manifest.resolve():
                raise FolioError("output would replace the manifest")
            write_epub(files, args.output)
            print("Wrote", args.output)
        count = sum(len(c.headings) for c in chapters)
        print(f"Validated {len(chapters)} chapters and {count} headings.")
    except (FolioError, OSError, RuntimeError) as error:
        print(f"folio: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
