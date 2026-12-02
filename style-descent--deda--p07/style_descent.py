#!/usr/bin/env python3
"""Trace explicit paragraph-family declarations in a packaged ODT."""
import argparse
from dataclasses import dataclass
import json
import sys
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile
import zlib

URI = "urn:oasis:names:tc:opendocument:xmlns:"
NS = {k: URI + v + ":1.0" for k, v in {
    "office": "office", "style": "style", "text": "text", "fo": "xsl-fo-compatible",
    "table": "table", "draw": "drawing", "svg": "svg-compatible"
}.items()}
NS["xml"] = "http://www.w3.org/XML/1998/namespace"
PREFIXES = {uri: prefix for prefix, uri in NS.items()}
MIME = b"application/vnd.oasis.opendocument.text"
MAX_XML = 32 * 1024 * 1024


def q(name):
    prefix, local = name.split(":", 1)
    return "{" + NS[prefix] + "}" + local


def display(name):
    if name.startswith("{"):
        uri, local = name[1:].split("}", 1)
        if uri in PREFIXES:
            return PREFIXES[uri] + ":" + local
    return name


class InputError(ValueError):
    pass


def read_part(archive, name, optional=False):
    members = [m for m in archive.infolist() if m.filename == name]
    if not members and optional:
        return None
    if len(members) != 1:
        raise InputError(f"{name}: expected one package member, found {len(members)}")
    if members[0].file_size > (MAX_XML if name.endswith(".xml") else 256):
        raise InputError(f"{name}: exceeds input size limit")
    return archive.read(members[0])


def xml_part(archive, name, root_tag, optional=False):
    raw = read_part(archive, name, optional)
    if raw is None:
        return None
    try:
        tree = ET.fromstring(raw)
    except (ET.ParseError, LookupError, ValueError) as exc:
        raise InputError(f"{name}: {exc}") from exc
    if tree.tag != q(root_tag):
        raise InputError(f"{name}: expected {root_tag}, got {display(tree.tag)}")
    return tree


@dataclass
class Style:
    name: str
    kind: str
    member: str
    parent: str
    props: dict

    def source(self):
        return {"kind": self.kind, "name": self.name, "member": self.member}


def get_style(node, kind, member):
    props = {}
    for group in node:
        if group.tag in (q("style:paragraph-properties"), q("style:text-properties")):
            for key, value in group.attrib.items():
                props[display(group.tag) + "/" + display(key)] = value
        if group.tag == q("style:paragraph-properties"):
            tabs = group.findall("style:tab-stops", NS)
            if len(tabs) > 1:
                raise InputError(f"{member}: paragraph style has duplicate tab-stops containers")
            if tabs:
                stops = []
                for stop in tabs[0].findall("style:tab-stop", NS):
                    if not stop.get(q("style:position")):
                        raise InputError(f"{member}: tab-stop is missing style:position")
                    stops.append(dict(sorted((display(k), v) for k, v in stop.attrib.items())))
                # Presence replaces the parent's whole list. [] is an explicit reset.
                props["style:paragraph-properties/style:tab-stops"] = stops
    return Style(node.get(q("style:name"), ""), kind, member,
                 node.get(q("style:parent-style-name"), ""), props)


BLOCKS = {q("text:p"), q("text:h")}
CONTAINERS = {q(n) for n in ("office:text", "text:section", "text:list",
              "text:list-item", "text:list-header", "text:numbered-paragraph")}
SKIP_INLINE = {q(n) for n in ("office:annotation", "text:note", "draw:frame",
                              "text:ruby-text")}


def blocks(body):
    stack = [body]
    while stack:
        item = stack.pop()
        if item.tag in BLOCKS:
            yield item
        elif item.tag in CONTAINERS:
            stack.extend(reversed(item))


def excerpt(node, limit=110):
    # Stop collecting as soon as the preview is full, even for text:s text:c.
    pieces = []
    size = 0
    stack = [node]
    while stack and size <= limit:
        item = stack.pop()
        if isinstance(item, str):
            part = item[:limit + 1 - size]
            pieces.append(part)
            size += len(part)
        elif item.tag == q("text:s"):
            try:
                count = int(item.get(q("text:c"), "1"))
            except ValueError as exc:
                raise InputError("invalid space count text:c") from exc
            if count < 1:
                raise InputError("text:c must be positive")
            stack.append(" " * min(count, limit + 1))
        elif item.tag in (q("text:tab"), q("text:line-break")):
            stack.append(" ")
        elif item.tag not in SKIP_INLINE:
            for child in reversed(item):
                if child.tail:
                    stack.append(child.tail)
                stack.append(child)
            if item.text:
                stack.append(item.text)
    joined = "".join(pieces)
    return joined[:limit] + ("…" if size > limit else "")


class Document:
    def __init__(self, path):
        with ZipFile(path) as archive:
            if read_part(archive, "mimetype") != MIME:
                raise InputError("expected an OpenDocument Text package")
            self.content = xml_part(archive, "content.xml", "office:document-content")
            styles = xml_part(archive, "styles.xml", "office:document-styles", optional=True)
        self.named = {}
        self.defaults = {}
        self.auto_content = {}
        if styles is not None:
            self.index(styles, "styles.xml")
        self.index(self.content, "content.xml")
        body = self.content.find("office:body/office:text", NS)
        if body is None:
            raise InputError("content.xml: missing office:body/office:text")
        self.paragraphs = list(blocks(body))

    def index(self, tree, member):
        for group in tree:
            if group.tag not in (q("office:styles"), q("office:automatic-styles")):
                continue
            if group.tag == q("office:automatic-styles") and member != "content.xml":
                continue  # A body reference can only select an automatic style from its own member.
            for node in group:
                if node.get(q("style:family")) != "paragraph":
                    continue
                if node.tag == q("style:default-style") and group.tag == q("office:styles"):
                    table, kind = self.defaults, "default"
                elif node.tag == q("style:style"):
                    table, kind = ((self.named, "named") if group.tag == q("office:styles")
                                   else (self.auto_content, "automatic"))
                else:
                    continue
                style = get_style(node, kind, member)
                if kind != "default" and not style.name:
                    raise InputError(f"{member}: unnamed paragraph style")
                if style.name in table:
                    raise InputError(f"{member}: duplicate {kind} paragraph style {style.name!r}")
                table[style.name] = style

    def describe(self, index):
        if not 1 <= index <= len(self.paragraphs):
            raise InputError(f"paragraph {index} outside 1..{len(self.paragraphs)}")
        node = self.paragraphs[index - 1]
        return {"index": index, "element": display(node.tag), "id": node.get(q("xml:id")),
                "text": excerpt(node), "style": node.get(q("text:style-name"))}

    def inspect(self, index):
        para = self.describe(index)
        name = para["style"]
        chain, seen, issues = [], set(), []
        while name:
            if not chain:
                selected = self.auto_content.get(name) or self.named.get(name)
            else:
                selected = self.named.get(name)
            if selected is None:
                issues.append(f"missing {'parent' if chain else 'paragraph'} style {name!r}")
                break
            identity = (selected.member, selected.kind, selected.name)
            if identity in seen:
                issues.append("inheritance cycle: " + " → ".join(x.name for x in chain) + " → " + name)
                break
            chain.append(selected)
            seen.add(identity)
            name = selected.parent
        chain.reverse()
        if "" in self.defaults:
            chain.insert(0, self.defaults[""])
        history = {}
        for style in chain:
            for key, value in style.props.items():
                history.setdefault(key, []).append({"value": value, **style.source()})
        return {"paragraph": para, "chain": [s.source() for s in chain],
                "properties": dict(sorted(history.items())), "issues": issues}


def compare(before, after):
    changes = {}
    for key in sorted(before["properties"].keys() | after["properties"].keys()):
        left = before["properties"].get(key, [])
        right = after["properties"].get(key, [])
        if left == right:
            continue
        if not left or not right:
            kind = "added" if right else "removed"
        elif left[-1]["value"] != right[-1]["value"]:
            kind = "value"
        elif left[-1] != right[-1]:
            kind = "source"
        else:
            kind = "overridden"
        changes[key] = {"change": kind, "before": left, "after": right}
    return {"before": before["paragraph"], "after": after["paragraph"], "changes": changes,
            "chain_before": before["chain"], "chain_after": after["chain"],
            "issues": [f"{side}: {msg}" for side, report in (("before", before), ("after", after))
                       for msg in report["issues"]]}


def origin(row):
    return f'{row["kind"]}/{row["name"] or "(paragraph)"}@{row["member"]}'


def format_value(value):
    if isinstance(value, list):
        if not value:
            return "[] (clear explicit stops)"
        entries = [", ".join(f"{key}={val}" for key, val in stop.items()) for stop in value]
        return "[" + " | ".join(entries) + "]"
    return value


def history(rows):
    return " → ".join(f'{format_value(r["value"])} [{origin(r)}]' for r in rows) or "∅"


def label(p):
    return f'#{p["index"]} {p["element"]} | {p["style"] or "(default)"} | {p["text"]}'


def render(cmd, result):
    if cmd == "list":
        return "\n".join(map(label, result)) or "(no body paragraphs)"
    if cmd == "inspect":
        lines = [label(result["paragraph"]), "Chain: " + " → ".join(map(origin, result["chain"]))]
        lines += [f"{k}  {history(v)}" for k, v in result["properties"].items()]
    else:
        lines = ["Before: " + label(result["before"]), "After:  " + label(result["after"])]
        if result["chain_before"] != result["chain_after"]:
            lines += ["Chain before: " + " → ".join(map(origin, result["chain_before"])),
                      "Chain after:  " + " → ".join(map(origin, result["chain_after"]))]
        for key, row in result["changes"].items():
            lines.extend([f'{row["change"]}  {key}', "  - " + history(row["before"]),
                          "  + " + history(row["after"])])
        if not result["changes"]:
            lines.append("(no property changes)")
    lines.extend("INCOMPLETE: " + message for message in result["issues"])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    for cmd, desc in (("list", "list body paragraphs"), ("inspect", "trace a paragraph"),
                      ("diff", "compare two paragraphs")):
        sub = commands.add_parser(cmd, help=desc)
        sub.add_argument("file", metavar="ODT")
        if cmd == "diff":
            sub.add_argument("after", metavar="AFTER_ODT")
        if cmd != "list":
            sub.add_argument("number", type=int, help="1-based paragraph number")
        if cmd == "diff":
            sub.add_argument("--after-number", type=int, help="independent paragraph number in AFTER_ODT")
        sub.add_argument("--json", action="store_true", help="write structured output to stdout")
    args = parser.parse_args()
    try:
        doc = Document(args.file)
        if args.cmd == "list":
            result = [doc.describe(i + 1) for i in range(len(doc.paragraphs))]
        else:
            result = doc.inspect(args.number)
            if args.cmd == "diff":
                after_number = args.number if args.after_number is None else args.after_number
                result = compare(result, Document(args.after).inspect(after_number))
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render(args.cmd, result))
        return int(args.cmd != "list" and bool(result["issues"]))
    except (InputError, OSError, BadZipFile, RuntimeError, zlib.error, EOFError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
