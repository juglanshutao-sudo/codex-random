#!/usr/bin/env python3
"""Audit source-level EPUB footnote round trips without extracting the archive."""
import argparse
from collections import Counter, defaultdict
import json
import posixpath
import re
import sys
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile

XHTML = "{http://www.w3.org/1999/xhtml}"
EPUB_TYPE = "{http://www.idpf.org/2007/ops}type"
OPF = "{http://www.idpf.org/2007/opf}"
OCF = "{urn:oasis:names:tc:opendocument:xmlns:container}"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
XML_BASE = "{http://www.w3.org/XML/1998/namespace}base"
XHTML_TYPE = "application/xhtml+xml"
NOTE = {"footnote", "endnote", "rearnote"}
NOTE_ROLES = {"doc-footnote", "doc-endnote"}
NOTE_GROUP = {"endnotes", "footnotes", "rearnotes"}
INLINE = {XHTML + name for name in ("span", "sup", "sub", "b", "i", "em", "strong", "small")}

class InputError(Exception):
    pass

class Unsupported(ValueError):
    pass

def ident(node):
    return node.get("id") or node.get(XML_ID)

def marked(node, types, roles):
    return bool(types.intersection(node.get(EPUB_TYPE, "").split()) or
                roles.intersection(node.get("role", "").split()))

def resolve(source, href):
    """Return a ZIP member and its separately decoded fragment."""
    try:
        url = urlsplit(href)
        if url.scheme or url.netloc or url.query or href.startswith(("/", "\\")):
            raise Unsupported("仅支持包内相对地址和 ID 片段")
        if re.search(r"%(?![0-9a-fA-F]{2})", href):
            raise Unsupported("无效的百分号转义")
        path = unquote(url.path, errors="strict")
        fragment = unquote(url.fragment, errors="strict")
    except (ValueError, UnicodeError) as e:
        raise Unsupported(str(e)) from e
    if "\\" in path or "\x00" in path or path.startswith("/") or fragment.startswith("epubcfi("):
        raise Unsupported("此路径或片段类型不受支持")
    dest = posixpath.normpath(posixpath.join(posixpath.dirname(source), path)) if path else source
    if dest == ".." or dest.startswith("../"):
        raise Unsupported("路径超出 EPUB 根目录")
    return dest, fragment

class Document:
    def __init__(self, tree):
        self.tree = tree
        self.ids = defaultdict(list)
        self.parents = {}
        for node in tree.iter():
            if ident(node):
                self.ids[ident(node)].append(node)
            for child in node:
                self.parents[child] = node

    def note_scope(self, target):
        node = target
        item = None
        while node is not None:
            if marked(node, NOTE, NOTE_ROLES):
                return node, "marked-note"
            if node.tag == XHTML + "li":
                item = node
            if marked(node, NOTE_GROUP, {"doc-endnotes"}):
                return (item, "grouped-list-item") if item is not None else (None, "note-collection")
            node = self.parents.get(node)
        return target, "target-subtree"

    def source_ids(self, anchor):
        """An inline wrapper is equivalent only when it encloses precisely the mark."""
        positions = [anchor]
        child = anchor
        parent = self.parents.get(child)
        while parent is not None and parent.tag in INLINE and only_child(parent, child):
            positions.append(parent)
            child, parent = parent, self.parents.get(parent)
        parent = anchor
        while len(parent) == 1 and parent[0].tag in INLINE and only_child(parent, parent[0]):
            parent = parent[0]
            positions.append(parent)
        return [ident(el) for el in positions if ident(el) and len(self.ids[ident(el)]) == 1]

def only_child(parent, child):
    return (len(parent) == 1 and parent[0] is child and
            not (parent.text or "").strip() and not (child.tail or "").strip())

def owned_links(scope):
    """Nested individual notes start a separate backlink ownership region."""
    pending = [scope]
    while pending:
        node = pending.pop()
        if node is not scope and marked(node, NOTE, NOTE_ROLES):
            continue
        if node.tag == XHTML + "a":
            yield node
        pending.extend(reversed(node))

class Book:
    def __init__(self, archive):
        self.zip = archive
        self.docs = {}
        self.total_read = 0
        self.notices = []
        names = archive.namelist()
        if len(names) > 50000 or len(set(names)) != len(names):
            raise InputError("ZIP 条目过多或存在同名条目")
        root = self.xml("META-INF/container.xml")
        packages = root.findall(f"{OCF}rootfiles/{OCF}rootfile")
        if not packages or not packages[0].get("full-path"):
            raise InputError("container.xml 缺少 rootfile")
        self.package = packages[0].attrib["full-path"]
        if len(packages) > 1:
            self.notices.append("仅检查默认的首个 rootfile")
        tree = self.xml(self.package)
        manifest = {}
        self.media = {}
        for item in tree.findall(f"{OPF}manifest/{OPF}item"):
            item_id, href = item.get("id"), item.get("href")
            if not item_id or not href or item_id in manifest:
                raise InputError("manifest 条目缺少 id、href 或存在重复 id")
            try:
                path, _ = resolve(self.package, href)
            except Unsupported:
                path = None
            manifest[item_id] = path
            if path:
                self.media[path] = item.get("media-type")
        spine = tree.find(OPF + "spine")
        if spine is None or not spine.findall(OPF + "itemref"):
            raise InputError("OPF 缺少 spine 或 itemref")
        self.spine = []
        for ref in spine.findall(OPF + "itemref"):
            item_id = ref.get("idref")
            if item_id not in manifest:
                raise InputError(f"spine 引用了缺失的 manifest id：{item_id}")
            path = manifest[item_id]
            if self.media.get(path) == XHTML_TYPE:
                self.spine.append(path)
            else:
                self.notices.append(f"跳过非本地 XHTML 的 spine 条目 {item_id}")

    def xml(self, path):
        try:
            info = self.zip.getinfo(path)
        except KeyError as e:
            raise InputError(f"缺少文件 {path}") from e
        self.total_read += info.file_size
        if info.file_size > 16 * 1024**2 or self.total_read > 128 * 1024**2:
            raise InputError(f"XML 资源超出读取限制：{path}")
        try:
            return ET.fromstring(self.zip.read(info))
        except (ET.ParseError, LookupError) as e:
            raise InputError(f"{path}: {e}") from e

    def doc(self, path):
        if path not in self.docs:
            tree = self.xml(path)
            if tree.tag != XHTML + "html":
                raise InputError(f"XHTML 根元素或命名空间无效：{path}")
            if tree.find(".//" + XHTML + "base[@href]") is not None or any(
                    XML_BASE in n.attrib for n in tree.iter()):
                raise InputError(f"暂不支持带 base 地址的文档：{path}")
            self.docs[path] = Document(tree)
        return self.docs[path]

    def locate(self, source, href):
        edge = {"href": href}
        try:
            if not href:
                raise ValueError("链接缺少 href")
            path, frag = resolve(source, href)
            edge.update(file=path, fragment=frag)
            if path not in self.media:
                raise ValueError("目的文件未列于 manifest")
            if self.media[path] != XHTML_TYPE:
                raise Unsupported("目的文件不是 XHTML")
            if not frag:
                raise ValueError("地址未指向具体 ID")
            if path not in self.zip.NameToInfo:
                raise ValueError("ZIP 中缺少目的文件")
            targets = self.doc(path).ids.get(frag, [])
            if len(targets) != 1:
                raise ValueError("目的 ID 重复" if targets else "目的 ID 不存在")
            edge["state"] = "resolved"
            return edge, targets[0]
        except Unsupported as e:
            edge.update(state="unsupported", reason=str(e))
        except ValueError as e:
            edge.update(state="broken", reason=str(e))
        return edge, None

    def audit(self):
        rows = []
        callers = defaultdict(set)
        for file in self.spine:
            doc = self.doc(file)
            ordinal = 0
            for node in doc.tree.iter(XHTML + "a"):
                if not marked(node, {"noteref"}, {"doc-noteref"}):
                    continue
                ordinal += 1
                edge, target = self.locate(file, node.get("href"))
                source_ids = doc.source_ids(node)
                row = dict(source_file=file, source_id=(source_ids[0] if source_ids else ident(node)),
                           source_ids=source_ids, ordinal=ordinal,
                           label=" ".join("".join(node.itertext()).split()), forward=edge,
                           returns=[])
                scope = None
                if target is not None:
                    scope, row["scope"] = self.doc(edge["file"]).note_scope(target)
                    if scope is None:
                        edge.update(state="unsupported", reason="地址指向整组注释，无法确认单项注释")
                    else:
                        callers[(edge["file"], scope)].update((file, sid) for sid in source_ids)
                rows.append((row, scope))
        for row, scope in rows:
            edge = row["forward"]
            if scope is None:
                status = "unsupported_forward" if edge["state"] == "unsupported" else "broken_forward"
            else:
                file = edge["file"]
                peers = callers[(file, scope)]
                status = self.check_returns(row, peers, file, scope)
            row.update(status=status, level=LEVEL[status])
        refs = [row for row, _ in rows]
        if not refs:
            self.notices.append("没有发现已标记的脚注引用，请核对正文的 noteref 语义")
        counts = Counter(r["level"] for r in refs)
        return dict(schema=1, package=self.package, spine=self.spine, notices=self.notices,
                    references=refs, summary=dict(references=len(refs), ok=counts["ok"],
                                                  warnings=counts["warning"], errors=counts["error"]))

    def check_returns(self, row, peers, file, scope):
        positions = {(row["source_file"], sid) for sid in row["source_ids"]}
        for anchor in owned_links(scope):
            explicit = marked(anchor, {"backlink"}, {"doc-backlink"})
            if not explicit:
                try:
                    if resolve(file, anchor.get("href", "")) not in peers:
                        continue
                except Unsupported:
                    continue
            edge, _ = self.locate(file, anchor.get("href"))
            addr = (edge.get("file"), edge.get("fragment"))
            if not explicit and (addr not in peers or edge["state"] != "resolved"):
                continue
            edge.update(marked=explicit, matches=addr in positions)
            row["returns"].append(edge)
        edges = row["returns"]
        if any(e["state"] == "broken" for e in edges):
            return "broken_return"
        if not positions:
            return "unaddressable_source"
        if any(e["state"] == "resolved" and (e["file"], e["fragment"]) not in peers for e in edges):
            return "wrong_return"
        if any(e["state"] == "unsupported" for e in edges):
            return "unsupported_return"
        if any(e["matches"] for e in edges):
            return "ok" if any(e["matches"] and e["marked"] for e in edges) else "ok_unmarked_return"
        return "shared_missing_return" if edges else "missing_return"

MESSAGES = {
    "ok": ("ok", "回到原标记"), "ok_unmarked_return": ("ok", "普通链接回到原标记"),
    "broken_forward": ("error", "正文链接失效"), "wrong_return": ("error", "回链落在其他位置"),
    "broken_return": ("error", "注释中的回链失效"), "missing_return": ("warning", "缺少回链"),
    "shared_missing_return": ("warning", "共享注释只回到其他引用"),
    "unaddressable_source": ("warning", "正文标记缺少唯一 ID"),
    "unsupported_forward": ("warning", "无法判定正文链接"),
    "unsupported_return": ("warning", "无法判定回链")}
LEVEL = {name: desc[0] for name, desc in MESSAGES.items()}

def human(report):
    summary = report["summary"]
    print(f"脚注往返 · {report['package']} · {len(report['spine'])} 个 XHTML spine 条目")
    for msg in report["notices"]:
        print(f"提示  {msg}")
    for row in report["references"]:
        source = row["source_file"] + "#" + (row["source_id"] or f"（引用 {row['ordinal']}）")
        print(f"[{row['level']}] {source} → {row['forward']['href']}  {MESSAGES[row['status']][1]}")
        for e in [row["forward"], *row["returns"]]:
            if e is not row["forward"] or "reason" in e:
                print("    ", e.get("href"), e.get("reason", ""))
    print("引用 {references}  正常 {ok}  建议 {warnings}  错误 {errors}".format(**summary))

def main():
    parser = argparse.ArgumentParser(description="检查 EPUB 脚注往返位置")
    parser.add_argument("book", help="本地 .epub 路径")
    parser.add_argument("--json", action="store_true", help="输出结构化报告")
    parser.add_argument("--strict", action="store_true", help="有建议或覆盖提示也以状态 1 退出")
    args = parser.parse_args()
    try:
        with ZipFile(args.book) as archive:
            report = Book(archive).audit()
    except (InputError, BadZipFile, OSError, RuntimeError, NotImplementedError, EOFError) as e:
        if args.json:
            print(json.dumps({"schema": 1, "error": str(e)}, ensure_ascii=False))
        else:
            print(f"无法检查：{e}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        human(report)
    summary = report["summary"]
    return int(bool(summary["errors"] or args.strict and (summary["warnings"] or report["notices"])))

if __name__ == "__main__":
    sys.exit(main())
