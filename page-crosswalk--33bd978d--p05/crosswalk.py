"""Local EPUB 3 print-pagination crosswalk. No extraction or network I/O."""
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
import posixpath
import re
from urllib.parse import quote, unquote, urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import cfi

OPF = "{http://www.idpf.org/2007/opf}"
EPUB = "{http://www.idpf.org/2007/ops}"
XHTML = "{http://www.w3.org/1999/xhtml}"
DC = "{http://purl.org/dc/elements/1.1/}"
XML = "{http://www.w3.org/XML/1998/namespace}"
OCF = "{urn:oasis:names:tc:opendocument:xmlns:container}"
SVG = "{http://www.w3.org/2000/svg}"
CONTENT = {"application/xhtml+xml", "image/svg+xml"}


class InputError(ValueError):
    """An unreadable or unsupported publication or locator."""


def clean(value):
    return " ".join((value or "").split())


def content(element):
    return clean("".join(element.itertext())) if element is not None else ""


def decode(part):
    if re.search(r"%(?![\da-fA-F]{2})", part):
        raise InputError("Malformed percent escape")
    try:
        return unquote(part, errors="strict")
    except UnicodeError as exc:
        raise InputError("Percent escapes must encode UTF-8") from exc


def resolve(source, href):
    """Return exact ZIP member and decoded ID. Split structural bytes before decoding."""
    try:
        url = urlsplit(href)
    except ValueError as exc:
        raise InputError("Invalid URI reference") from exc
    if url.scheme or url.netloc or href.startswith("/") or url.query:
        raise InputError("Expected a local, relative EPUB path without a query")
    if re.search("%2f|%5c", url.path, re.I):
        raise InputError("Encoded path separator in EPUB reference")
    path = decode(url.path)
    if "\\" in path or "\x00" in path or any(ord(c) < 32 for c in href):
        raise InputError("Invalid character in EPUB reference")
    if path:
        path = posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
    else:
        path = source
    if not path or path in {".", ".."} or path.startswith(("../", "/")):
        raise InputError("Reference leaves the EPUB container")
    return path, decode(url.fragment)


def locator(path, fragment=""):
    ref = quote(path, safe="/")
    return ref + "#" + quote(fragment, safe="") if fragment else ref


class Archive:
    def __init__(self, archive):
        self.zip = archive
        members = archive.infolist()
        if len(members) > 50000:
            raise InputError("Container exceeds the 50000-entry limit")
        names = [entry.filename for entry in members]
        if len(set(names)) != len(names):
            raise InputError("Container has duplicate ZIP member names")
        self.names = set(names)
        self.spent = 0

    def xml(self, path):
        if path not in self.names:
            raise InputError(f"Missing member {path}")
        size = self.zip.getinfo(path).file_size
        self.spent += size
        if size > 24 * 1024**2 or self.spent > 96 * 1024**2:
            raise InputError("XML parsing limit exceeded (24 MiB per file, 96 MiB total)")
        try:
            return ET.fromstring(self.zip.read(path))
        except (ET.ParseError, ValueError, RuntimeError, LookupError) as exc:
            raise InputError(f"Cannot read {path}: {exc}") from exc


@dataclass
class Page:
    label: str
    reference: str | None
    file: str | None
    position: int | None
    section: str
    source: str
    marker_label: str | None
    status: str
    listed_href: str | None = None
    text_slot: int | None = None
    utf16_offset: int | None = None


@dataclass
class Document:
    file: str
    title: str
    ids: dict = field(default_factory=lambda: defaultdict(list))
    headings: list = field(default_factory=list)
    heading_positions: list = field(default_factory=list)
    markers: dict = field(default_factory=dict)
    boundaries: dict = field(default_factory=lambda: defaultdict(list))
    positions: list = field(default_factory=list)
    root: object = None
    node_positions: dict = field(default_factory=dict)
    element_steps: list = field(default_factory=list)

    def section(self, pos):
        index = bisect_right(self.heading_positions, pos) - 1
        return self.headings[index] if index >= 0 else self.title


def inline_text(element):
    """Include alternative text at the correct position among inline children."""
    pieces = []
    pending = [element]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            pieces.append(item)
            continue
        replacement = item.get("aria-label")
        if item.tag == XHTML + "img":
            replacement = item.get("alt", item.get("title", ""))
        if replacement is not None:
            pieces.append(replacement)
            continue
        if item.text:
            pieces.append(item.text)
        elif not len(item) and item.get("title"):
            pieces.append(item.get("title"))
        for child in reversed(item):
            if child.tail:
                pending.append(child.tail)
            pending.append(child)
    return clean("".join(pieces))


def element_label(element, ids=None):
    if ids and element.get("aria-labelledby"):
        names = [inline_text(ids[key]) for key in element.get("aria-labelledby").split() if key in ids]
        if any(names):
            return clean(" ".join(names))
    return clean(element.get("aria-label")) or clean(element.get("title")) or inline_text(element)


def inspect_document(path, root):
    title = content(root.find(f"{XHTML}head/{XHTML}title")) or content(root.find(SVG + "title")) or path
    document = Document(path, title)
    document.root = root
    nodes = list(root.iter())
    document.node_positions = {n: i for i, n in enumerate(nodes)}
    paths = {root: ()}
    for node in nodes:
        prefix = paths.pop(node)
        document.element_steps.append(prefix)
        for n, child in enumerate(node, 1):
            paths[child] = prefix + (2*n,)

    id_elements = {}
    for pos, node in enumerate(nodes):
        for key in {node.get("id"), node.get(XML + "id")} - {None, ""}:
            document.ids[key].append(pos)
            id_elements[key] = node
    for pos, node in enumerate(nodes):
        if node.tag in {XHTML + f"h{n}" for n in range(1, 7)}:
            title = content(node)
            if title:
                document.headings.append(title)
                document.heading_positions.append(pos)
        if ("pagebreak" in node.get(EPUB + "type", "").split()
                or "doc-pagebreak" in node.get("role", "").split()):
            key = node.get("id") or node.get(XML + "id")
            document.markers[pos] = (key, element_label(node, id_elements))
    return document


class Crosswalk:
    def __init__(self):
        self.title = ""
        self.package = ""
        self.page_sources = []
        self.documents = {}
        self.pages = []
        self.issues = []
        self.spine = []
        self.nav = None
        self._matched = set()
        self.package_xml = None
        self.spine_ids = {}

    def issue(self, severity, code, where, detail, action):
        self.issues.append(dict(severity=severity, code=code, location=where, detail=detail, action=action))

    def add(self, page):
        index = len(self.pages)
        self.pages.append(page)
        if page.position is not None:
            doc = self.documents[page.file]
            point = doc.element_steps[page.position]
            if page.text_slot is not None:
                point += (page.text_slot * 2 + 1, page.utf16_offset)
            doc.boundaries[point].append(index)

    def cfi_destination(self, path, fragment):
        paths = cfi.parts(fragment)
        if len(paths) == 2:
            if path != self.package:
                raise cfi.UnsupportedCFI("CFI indirection must start at the package")
            origin = cfi.point(self.package_xml, paths[0])
            if origin.text_slot is not None or origin.element.tag != OPF + "itemref":
                raise cfi.InvalidCFI("CFI package step must end at a spine itemref")
            path = self.spine_ids.get(origin.element.get("idref"))
        if path not in self.documents:
            raise cfi.InvalidCFI("CFI does not address an indexed content document")
        doc = self.documents[path]
        return doc, cfi.point(doc.root, paths[-1])

    def add_link(self, node, ordinal, nav_ids):
        href = node.get("href", "")
        label = element_label(node, nav_ids)
        where = f"{self.nav} [page-list link {ordinal}]"
        path = ref = None
        try:
            if not href:
                raise InputError("Missing page-list href")
            path, fragment = resolve(self.nav, href)
            ref = locator(path, fragment)
            text_slot = offset = None
            if fragment.startswith("epubcfi("):
                doc, point = self.cfi_destination(path, fragment)
                path = doc.file
                pos = doc.node_positions[point.element]
                text_slot, offset = point.text_slot, point.utf16_offset
            else:
                if path not in self.documents:
                    raise InputError(f"Target is outside the indexed spine or unreadable: {path}")
                doc = self.documents[path]
                positions = doc.ids.get(fragment, []) if fragment else [0]
                if len(positions) != 1:
                    problem = "Ambiguous" if positions else "Missing"
                    raise InputError(f"{problem} destination ID {fragment!r} in {path}")
                pos = positions[0]
        except cfi.UnsupportedCFI as exc:
            self.issue("warning", "unsupported-fragment", where, str(exc),
                       "Inspect this CFI syntax in a CFI-capable reading system.")
            self.add(Page(label, ref, path, None, "", "page-list", None, "unchecked", href))
            return
        except (InputError, cfi.InvalidCFI) as exc:
            self.issue("error", "unresolved-link", where, str(exc),
                       "Correct the page-list href or the destination ID and rebuild the EPUB.")
            self.add(Page(label, ref, path, None, "", "page-list", None, "unresolved", href))
            return
        if not label:
            self.issue("error", "empty-list-label", where, href, "Supply the page label used by the source edition.")
        marker = doc.markers.get(pos) if text_slot is None else None
        marker_label = None
        if marker is None:
            source, status = "page-list", "list-only"
            self.issue("info", "list-only", where, ref,
                       "Confirm this intentional page destination or add a semantic page break.")
        else:
            source, status = "both", "matched"
            self._matched.add((path, pos))
            marker_label = marker[1]
            if marker_label != label:
                status = "label-conflict"
                self.issue("warning", "label-conflict", where, f"List {label!r}, marker {marker_label!r} at {ref}",
                           "Compare both labels with the cited edition.")
        self.add(Page(label, ref, path, pos, doc.section(pos), source, marker_label, status, href, text_slot, offset))

    def finish(self):
        for path, doc in self.documents.items():
            for pos, (key, label) in doc.markers.items():
                target = locator(path, key) if key else None
                if not label:
                    self.issue("warning", "unnamed-marker", target or path, f"Element {pos}",
                               "Add the source page label in aria-label, title, or element text.")
                if (path, pos) in self._matched:
                    continue
                if key and len(doc.ids[key]) != 1:
                    target = None
                self.add(Page(label, target, path, pos, doc.section(pos), "marker", label, "marker-only"))
                self.issue("warning", "marker-only", target or path, f"Marker {label!r} at element {pos}",
                           "Give the marker a unique ID and include its destination in the page list.")
            doc.positions = sorted(doc.boundaries)
        by_label = defaultdict(set)
        listed = Counter()
        for n, page in enumerate(self.pages):
            for name in {page.label, page.marker_label} - {None, ""}:
                key = (page.file, page.position, page.text_slot, page.utf16_offset) if page.position is not None else ("unresolved", n)
                by_label[name].add(key)
            if page.listed_href is not None and page.position is not None:
                listed[(page.file, page.position, page.text_slot, page.utf16_offset)] += 1
        spine_ranks = {path: i for i, path in enumerate(self.spine)}
        previous = None
        for page in self.pages:
            if page.listed_href is None or page.position is None:
                continue
            doc = self.documents[page.file]
            point = doc.element_steps[page.position]
            if page.text_slot is not None:
                point += (page.text_slot * 2 + 1, page.utf16_offset)
            rank = (spine_ranks[page.file], point)
            if previous and rank < previous[0]:
                self.issue("info", "list-order-differs", self.nav,
                           f"List moves from {previous[1]!r} to an earlier location at {page.label!r}.",
                           "Confirm whether the page list follows the print edition or digital order.")
            previous = (rank, page.label)
        for name, locations in by_label.items():
            if len(locations) > 1:
                self.issue("warning", "ambiguous-label", self.nav or self.package,
                           f"{name!r} has {len(locations)} destinations",
                           "Use the digital reference to select an edition section with this label.")
        for (path, pos, slot, offset), count in listed.items():
            if count > 1:
                self.issue("warning", "repeated-destination", path, f"{count} page links point to element {pos}",
                           "Check whether the labels intentionally share a destination.")

    def lookup(self, label):
        matches = [p for p in self.pages if label and label in {p.label, p.marker_label}]
        return self.query_result(matches, "page", label)

    @staticmethod
    def query_result(matches, kind, query):
        positions = {(p.file, p.position, p.text_slot, p.utf16_offset) for p in matches}
        uncertain = any(p.position is None for p in matches)
        labels = {p.label for p in matches}
        conflicts = any(p.status == "label-conflict" for p in matches)
        if not matches:
            state = "not-found"
        elif len(positions) > 1 or (kind == "location" and len(labels) > 1) or conflicts:
            state = "ambiguous"
        elif uncertain or (kind == "page" and all(p.reference is None for p in matches)):
            state = "unresolved"
        else:
            state = "found"
        return {"query": query, "kind": kind, "state": state, "pages": [asdict(p) for p in matches]}

    def locate(self, reference):
        path, fragment = resolve("", reference)
        if fragment.startswith("epubcfi("):
            try:
                doc, point = self.cfi_destination(path, fragment)
            except (cfi.InvalidCFI, cfi.UnsupportedCFI) as exc:
                result = self.query_result([], "location", reference)
                result.update(state="unresolved", reason=str(exc))
                return result
            pos = doc.node_positions[point.element]
            coordinate = point.steps
        else:
            doc = self.documents.get(path)
            if doc is None:
                return self.query_result([], "location", reference)
            locations = doc.ids.get(fragment, []) if fragment else [0]
            if len(locations) != 1:
                result = self.query_result([], "location", reference)
                if locations:
                    result["state"] = "ambiguous"
                return result
            pos = locations[0]
            coordinate = doc.element_steps[pos]
        i = bisect_right(doc.positions, coordinate) - 1
        matches = [self.pages[n] for n in doc.boundaries[doc.positions[i]]] if i >= 0 else []
        result = self.query_result(matches, "location", reference)
        result["section"] = doc.section(pos)
        result["basis"] = ("exact" if i >= 0 and doc.positions[i] == coordinate else
                           "preceding-in-document" if i >= 0 else "before-first-boundary")
        return result

    def report(self):
        counts = Counter(p.status for p in self.pages)
        return {"schema": 1, "title": self.title, "package": self.package, "navigation": self.nav,
                "pagination_sources": self.page_sources, "spine": self.spine,
                "counts": dict(sorted(counts.items())), "findings": self.issues,
                "pages": [asdict(p) for p in self.pages]}


def load(filename):
    with ZipFile(filename) as book:
        archive = Archive(book)
        container = archive.xml("META-INF/container.xml")
        roots = container.findall(f"{OCF}rootfiles/{OCF}rootfile")
        if not roots:
            raise InputError("No package listed in META-INF/container.xml")
        index = Crosswalk()
        index.package, _ = resolve("", roots[0].get("full-path", ""))
        package = archive.xml(index.package)
        if package.tag != OPF + "package" or package.get("version", "").split(".")[0] != "3":
            raise InputError("A packaged EPUB 3 publication is required")
        index.package_xml = package
        index.title = content(package.find(f"{OPF}metadata/{DC}title")) or filename
        meta = package.findall(f"{OPF}metadata/{OPF}meta")
        index.page_sources = [content(e) for e in meta if e.get("property") == "pageBreakSource" and content(e)]
        sources = {e.get("id"): content(e) for e in package.findall(f"{OPF}metadata/{DC}source")}
        for e in meta:
            if e.get("property") == "source-of" and content(e) == "pagination":
                source = sources.get(e.get("refines", "").removeprefix("#"))
                if source and source not in index.page_sources:
                    index.page_sources.append(source)
        manifest = {e.get("id"): e for e in package.findall(f"{OPF}manifest/{OPF}item")}
        navs = [e for e in manifest.values() if "nav" in e.get("properties", "").split()]
        if len(navs) != 1:
            raise InputError("Expected one navigation document in the manifest")
        index.nav, _ = resolve(index.package, navs[0].get("href", ""))
        nav_root = archive.xml(index.nav)
        for item in package.findall(f"{OPF}spine/{OPF}itemref"):
            key = item.get("idref")
            elem = manifest.get(key)
            try:
                if elem is None or not elem.get("href"):
                    raise InputError(f"Unresolved spine item {key!r}")
                path, _ = resolve(index.package, elem.get("href"))
                index.spine.append(path)
                index.spine_ids[key] = path
                if elem.get("media-type") not in CONTENT:
                    index.issue("warning", "unindexed-spine", path, elem.get("media-type"),
                                "Inspect non-XHTML/SVG spine content and its fallback separately.")
                    continue
                if path not in index.documents:
                    root = nav_root if path == index.nav else archive.xml(path)
                    index.documents[path] = inspect_document(path, root)
            except InputError as exc:
                index.issue("error", "unreadable-spine", index.package, str(exc),
                            "Repair the package or the named spine member.")
        lists = [n for n in nav_root.iter(XHTML + "nav") if "page-list" in n.get(EPUB + "type", "").split()]
        if not lists:
            index.issue("info", "no-page-list", index.nav, "No declared page list.",
                        "Use any semantic markers below or check the edition for pagination.")
        if len(lists) > 1:
            index.issue("error", "multiple-page-lists", index.nav, f"{len(lists)} page lists",
                        "Consolidate the publication's page list.")
        nav_ids = {n.get("id"): n for n in nav_root.iter() if n.get("id")}
        ordinal = 0
        for nav in lists:
            for link in nav.iter(XHTML + "a"):
                ordinal += 1
                index.add_link(link, ordinal, nav_ids)
        index.finish()
        return index
