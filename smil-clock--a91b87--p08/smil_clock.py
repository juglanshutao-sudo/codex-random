#!/usr/bin/env python3
"""Build a sequenced-audio ledger and query book or source time."""
import argparse
import json
import os
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

from timeline import Excerpt, Timeline, micros


NAMESPACES = {"", "http://www.w3.org/2001/SMIL20/", "http://www.w3.org/ns/SMIL"}
XML = "{http://www.w3.org/XML/1998/namespace}"
COMMON = {"id", XML + "id", XML + "lang", "class", "title", "lang"}
ATTRIBUTES = {
    "smil": {"version"}, "body": {"dur"}, "seq": {"dur"},
    "par": {"dur", "endsync"}, "text": {"src", "type", "region"},
    "audio": {"src", "type", "region", "clipBegin", "clipEnd", "clip-begin", "clip-end"},
}


def split_tag(tag):
    namespace, _, name = tag.rpartition("}")
    return namespace.removeprefix("{"), name


def local_path(path):
    """A reproducible lexical key relative to the invocation directory."""
    return os.path.relpath(os.path.normpath(path))


def source_key(document, reference):
    if not reference or not reference.strip() or reference != reference.strip():
        raise ValueError("audio needs a local src")
    parts = urlsplit(reference)
    if parts.scheme or parts.netloc or "?" in reference or "#" in reference or reference.startswith("/"):
        raise ValueError(f"src needs a relative local file URI: {reference!r}")
    if re.search(r"%(?![0-9a-fA-F]{2})", reference):
        raise ValueError(f"invalid percent escape in src: {reference!r}")
    decoded = unquote(parts.path, errors="strict")
    if not decoded or decoded.startswith("/") or "\\" in decoded or any(ord(ch) < 32 for ch in decoded):
        raise ValueError(f"invalid local src: {reference!r}")
    return local_path(document.parent / decoded)


def read_document(document):
    root = ET.parse(document).getroot()
    ns, name = split_tag(root.tag)
    if name != "smil" or ns not in NAMESPACES:
        raise ValueError("expected a SMIL document")
    ident = local_path(document)
    clips = []
    ids = set()

    def name_of(node):
        namespace, tag = split_tag(node.tag)
        if namespace != ns:
            raise ValueError(f"unexpected namespace on {tag}")
        return tag

    def attributes(node, tag):
        unknown = node.attrib.keys() - COMMON - ATTRIBUTES[tag]
        if unknown:
            raise ValueError(f"<{tag}> unsupported attribute {sorted(unknown)[0]}")
        id_value = node.get("id") or node.get(XML + "id")
        if id_value:
            if id_value in ids:
                raise ValueError(f"duplicate playback id: {id_value}")
            ids.add(id_value)
        return id_value

    def bound(node, modern, legacy):
        values = [node.get(k) for k in (modern, legacy) if k in node.attrib]
        if len(values) != 1:
            raise ValueError(f"expected one {modern} or {legacy} attribute")
        return micros(values[0])

    def visit(node, anchor, depth=0):
        tag = name_of(node)
        if tag not in {"audio", "body", "seq", "par"}:
            raise ValueError(f"unsupported timed element <{tag}>")
        if depth > 128:
            raise ValueError("container nesting exceeds 128 levels")
        anchor = attributes(node, tag) or anchor
        if tag == "audio":
            if len(node):
                raise ValueError("<audio> cannot contain child elements")
            start = bound(node, "clipBegin", "clip-begin")
            end = bound(node, "clipEnd", "clip-end")
            if start >= end:
                raise ValueError(f"{anchor or '<audio>'}: clip end must exceed begin")
            source = source_key(document, node.get("src"))
            clips.append(Excerpt(ident, anchor, source, start, end))
            return end - start

        if tag == "par" and node.get("endsync", "last") != "last":
            raise ValueError("only endsync=last is supported")
        streams = 0
        texts = 0
        duration = 0
        for child in node:
            child_tag = name_of(child)
            if child_tag == "text" and tag == "par":
                attributes(child, "text")
                if len(child) or not child.get("src"):
                    raise ValueError("expected a leaf <text> with src")
                texts += 1
                continue
            if child_tag not in {"audio", "par", "seq"}:
                raise ValueError(f"unsupported <{child_tag}> under <{tag}>")
            streams += 1
            if tag == "par" and streams > 1:
                raise ValueError("parallel audio streams cannot form a sequential clock")
            duration += visit(child, anchor, depth + 1)
        if streams == 0 or texts > 1:
            raise ValueError(f"<{tag}> needs audio and supports at most one text sibling")
        if "dur" in node.attrib and micros(node.get("dur")) != duration:
            raise ValueError(f"<{tag}> dur differs from its calculated clips")
        return duration

    attributes(root, "smil")
    children = [name_of(child) for child in root]
    if children not in (["body"], ["head", "body"]):
        raise ValueError("expected optional head followed by one body")
    visit(root[-1], "")
    return clips


def compile_book(documents):
    items = []
    for document in documents:
        try:
            items.extend(read_document(document))
        except (ET.ParseError, ValueError, LookupError) as exc:
            raise ValueError(f"{document}: {exc}") from exc
    return Timeline(items)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    ledger = commands.add_parser("ledger", help="export all clip ranges and source discontinuities")
    seek = commands.add_parser("seek", help="resolve elapsed book time to the audio source")
    seek.add_argument("time", help="book clock, e.g. 02:15.500")
    locate = commands.add_parser("locate", help="find every book occurrence of a source time")
    locate.add_argument("source", help="local media path copied from the ledger")
    locate.add_argument("time", help="source clock, e.g. 11.5s")
    excerpt = commands.add_parser("excerpt", help="map a book interval to an ordered source edit list")
    excerpt.add_argument("start")
    excerpt.add_argument("end")
    for cmd in (ledger, seek, locate, excerpt):
        cmd.add_argument("documents", type=Path, nargs="+", help="local SMIL files in playback order")
    args = parser.parse_args()
    try:
        book = compile_book(args.documents)
        if args.command == "ledger":
            output = book.ledger()
        elif args.command == "seek":
            output = book.seek(micros(args.time))
        elif args.command == "excerpt":
            output = book.excerpt(micros(args.start), micros(args.end))
        else:
            source = local_path(args.source)
            time = micros(args.time)
            output = {"source": source, "source_us": time, "source_known": source in book.by_source,
                      "matches": book.locate(source, time)}
        print(json.dumps(output, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"smil-clock: {exc}\n")


if __name__ == "__main__":
    main()
