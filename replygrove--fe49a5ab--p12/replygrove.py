"""Reconstruct an evidence-preserving thread forest from a local mbox."""
import argparse
from collections import defaultdict
from email import policy
from email.parser import BytesHeaderParser
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

ATOM = r"[a-zA-Z0-9!#$%&'*+/=?^_\x60{|}~-]+"
DOT = rf"{ATOM}(?:\.{ATOM})*"
QLOCAL = r'"(?:[ -!#-\x5b\x5d-~]|\\[ -~])*"'
LITERAL = r"\[(?:[!-Z^-~]|\\[ -~])*\]"
ID = re.compile(rf"<({DOT}|{QLOCAL})@({DOT}|{LITERAL})>")


def identifiers(value):
    """Scan outside comments or quoted prose; keep case, normalize quoted atoms."""
    result = []
    pos = depth = 0
    quoted = False
    while pos < len(value):
        char = value[pos]
        if (depth or quoted) and char == "\\":
            pos += 2
            continue
        if depth:
            depth += (char == "(") - (char == ")")
        elif quoted:
            quoted = char != '"'
        elif char == "(":
            depth = 1
        elif char == '"':
            quoted = True
        elif char == "<":
            match = ID.match(value, pos)
            if match:
                local, domain = match.groups()
                if local.startswith('"'):
                    content = re.sub(r"\\(.)", r"\1", local[1:-1])
                    if re.fullmatch(DOT, content):
                        local = content
                    else:
                        local = '"' + content.replace("\\", "\\\\").replace('"', '\\"') + '"'
                result.append(f"<{local}@{domain}>")
                pos = match.end()
                continue
        pos += 1
    return result


def one_line(value):
    return " ".join("".join(c if c.isprintable() else " " for c in value).split())


def read_sources(path):
    """Hash raw input; keep only the header of the message currently being read."""
    digest = sha256()
    parser = BytesHeaderParser(policy=policy.default)
    sources = []
    start = None
    headers = bytearray()

    def finish():
        msg = parser.parsebytes(bytes(headers))
        fields = defaultdict(list)
        for key, value in msg.raw_items():
            if key.lower() in ("message-id", "references", "in-reply-to"):
                fields[key.lower()].append(re.sub(r"\r?\n[ \t]+", " ", value))
        def listed(key):
            return [mid for value in fields[key] for mid in identifiers(value)]
        # raw_items exposes non-ASCII header bytes using surrogateescape.
        # Decode display evidence independently from the ASCII identifier grammar.
        display = {}
        undecodable = {}
        for key, values in fields.items():
            if not values:
                continue
            display[key] = []
            for index, value in enumerate(values):
                encoded = value.encode("utf-8", "surrogateescape")
                try:
                    text = encoded.decode("utf-8")
                except UnicodeDecodeError:
                    text = encoded.decode("utf-8", "backslashreplace")
                    undecodable[f"{key}[{index}]"] = encoded.hex()
                display[key].append(text)
        sources.append(dict(ordinal=len(sources)+1, offset=start,
                            subject=one_line(str(msg.get("Subject", ""))),
                            message_ids=listed("message-id"), references=listed("references"),
                            in_reply_to=listed("in-reply-to"),
                            raw_headers=display))
        if undecodable:
            sources[-1]["undecodable_header_hex"] = undecodable

    offset = 0
    with Path(path).open("rb") as stream:
        for line in stream:
            digest.update(line)
            if line.startswith(b"From "):
                if start is not None:
                    finish()
                start = offset
                headers.clear()
                reading = True
            elif start is None:
                raise ValueError("expected an mbox beginning with a 'From ' envelope separator")
            elif reading:
                if line in (b"\n", b"\r\n"):
                    reading = False
                else:
                    headers.extend(line)
            offset += len(line)
    if start is not None:
        finish()
    return sources, digest.hexdigest()


class Components:
    """For a forest, joining different components is exactly the safe cycle test."""
    def __init__(self, keys):
        self.leader = {key:key for key in keys}
        self.size = dict.fromkeys(keys, 1)

    def find(self, key):
        while self.leader[key] != key:
            self.leader[key] = self.leader[self.leader[key]]
            key = self.leader[key]
        return key

    def join(self, first, second):
        a, b = self.find(first), self.find(second)
        if a == b:
            return False
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.leader[b] = a
        self.size[a] += self.size[b]
        return True


def inspect_box(path):
    sources, digest = read_sources(path)
    nodes = {}
    issues = []
    direct, inferred = [], []

    def issue(kind, src, **detail):
        issues.append(dict(kind=kind, source=src, **detail))

    def node(key, source):
        nodes[key] = dict(key=key, source=source, parent=None, evidence=[])

    for row in sources:
        src = row["ordinal"]
        ids = row["message_ids"]
        key = ids[0] if ids else None
        if not key:
            issue("missing-id", src)
        elif key in nodes:
            issue("duplicate-id", src, id=key, first_source=nodes[key]["source"])
            key = None
        if len(ids) > 1:
            issue("multiple-message-ids", src, ids=ids)
        row["key"] = key or f"record:{src}"
        node(row["key"], src)

    for row in sources:
        src, refs, reply = row["ordinal"], row["references"], row["in_reply_to"]
        chain = refs or reply[:1]
        for key in chain:
            if key not in nodes:
                node(key, None)
        if refs and reply and refs[-1] != reply[0]:
            issue("header-disagreement", src, references_parent=refs[-1], reply_parent=reply[0])
        if chain:
            direct.append((row["key"], chain[-1], src, "References" if refs else "In-Reply-To"))
            inferred.extend((child, parent, src, "References adjacency")
                            for parent, child in zip(chain, chain[1:]))

    forest = Components(nodes)
    for child, parent, src, field in direct + inferred:
        item = nodes[child]
        evidence = dict(source=src, field=field)
        if item["parent"] == parent:
            item["evidence"].append(evidence)
        elif item["parent"] is not None:
            issue("conflicting-parent", src, child=child, proposed=parent, kept=item["parent"], field=field)
        elif forest.join(child, parent):
            item["parent"] = parent
            item["evidence"].append(evidence)
        else:
            issue("cycle", src, child=child, proposed=parent, field=field)
    roots = [k for k,v in nodes.items() if v["parent"] is None]
    return dict(schema="replygrove/1", archive=dict(name=Path(path).name, sha256=digest),
                summary=dict(messages=len(sources), missing=sum(v["source"] is None for v in nodes.values()),
                             roots=len(roots), issues=len(issues)),
                roots=roots, nodes=list(nodes.values()), sources=sources, issues=issues)


def render_tree(doc):
    summary = doc["summary"]
    lines = [f'{summary["messages"]} messages | {summary["roots"]} roots | {summary["missing"]} missing | {summary["issues"]} issues']
    children = defaultdict(list)
    lookup = {n["key"]:n for n in doc["nodes"]}
    for n in doc["nodes"]:
        children[n["parent"]].append(n["key"])
    stack = [(root,0) for root in reversed(doc["roots"])]
    while stack:
        key, depth = stack.pop()
        src = lookup[key]["source"]
        label = "[missing]" if src is None else f'#{src} {doc["sources"][src-1]["subject"] or "(no subject)"}'
        indent = "  " * min(depth, 16) + (f"…({depth}) " if depth > 16 else "")
        lines.append(f"{indent}{key}  {label}")
        stack.extend((child,depth+1) for child in reversed(children[key]))
    for issue in doc["issues"]:
        detail = ", ".join(f"{k}={v}" for k,v in issue.items() if k not in ("kind","source"))
        lines.append(f'! #{issue["source"]} {issue["kind"]} {detail}'.rstrip())
    return "\n".join(lines)+"\n"


def explain(doc, key):
    by_key = {n["key"]: n for n in doc["nodes"]}
    if key not in by_key:
        raise ValueError(f"unknown node {key!r}; use the forest to find its key")
    sources = doc["sources"]
    ancestry = []
    current = key
    while current is not None:
        node = by_key[current]
        accepted = []
        for evidence in node["evidence"]:
            source = sources[evidence["source"]-1]
            accepted.append(dict(ordinal=source["ordinal"], offset=source["offset"], field=evidence["field"]))
        ancestry.append(dict(key=current, source=node["source"], parent=node["parent"], accepted=accepted))
        current = node["parent"]
    keys = {n["key"] for n in ancestry}
    ordinals = {n["source"] for n in ancestry if n["source"] is not None}
    issues = [i for i in doc["issues"] if i["source"] in ordinals or
              any(i.get(field) in keys for field in ("child", "id", "proposed", "kept"))]
    return dict(schema="replygrove/explain/1", archive=doc["archive"], requested=key,
                ancestry=ancestry, issues=issues)


def render_explanation(explanation):
    lines = [f'Ancestry of {explanation["requested"]}', f'Archive SHA-256 {explanation["archive"]["sha256"]}']
    for node in explanation["ancestry"]:
        source = f'#{node["source"]}' if node["source"] else "[missing]"
        lines.append(f'{node["key"]}  {source}')
        for item in node["accepted"]:
            lines.append(f'  parent from #{item["ordinal"]}, byte {item["offset"]}, {item["field"]}')
    for issue in explanation["issues"]:
        lines.append("! " + json.dumps(issue, ensure_ascii=False))
    return "\n".join(lines)+"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mbox", type=Path)
    parser.add_argument("--format", choices=["tree","json"], default="tree")
    parser.add_argument("-o", "--output", type=Path, help="atomically replace the named output")
    parser.add_argument("--explain", metavar="NODE", help="follow an accepted ancestry path and its disputed claims")
    args = parser.parse_args()
    try:
        if args.output and args.output.exists() and args.output.samefile(args.mbox):
            raise ValueError("output resolves to the input archive")
        doc = inspect_box(args.mbox)
        if args.explain is not None:
            doc = explain(doc, args.explain)
        if args.format == "json":
            content = json.dumps(doc, indent=2, ensure_ascii=True)+"\n"
        else:
            content = render_explanation(doc) if args.explain is not None else render_tree(doc)
        if args.output is None:
            sys.stdout.write(content)
            return
        temp = None
        try:
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.output.parent, delete=False) as f:
                temp = f.name
                f.write(content)
            os.replace(temp, args.output)
        finally:
            if temp and os.path.exists(temp):
                os.unlink(temp)
    except (ValueError,OSError) as exc:
        parser.exit(2, f"replygrove: {exc}\n")


if __name__ == "__main__":
    main()
