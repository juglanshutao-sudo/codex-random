"""Iterative FF[4] collection parser; byte offsets are in the original file."""
from bisect import bisect_left
from dataclasses import dataclass, field
import re


SPACE = re.compile(rb"[ \t\r\n\v\f]*")
IDENT = re.compile(rb"[A-Z]+")
DELIM = re.compile(rb"[\\\]]")
VALUE_TOKEN = re.compile(rb"\\(\r\n|\n\r|[\s\S])|\r\n|\n\r|[\r\n]")


class Syntax(ValueError):
    pass


@dataclass
class Node:
    id: int
    parent: int | None
    start: int
    line: int
    end: int = 0
    children: list = field(default_factory=list)
    values: dict = field(default_factory=dict)
    duplicate: str | None = None


def parse(data):
    newlines = [m.start() for m in re.finditer(rb"\r\n|\n\r|[\r\n]", data)]
    games, stack = [], []
    i = 0

    def fail(reason):
        raise Syntax(f"byte {i}, line {1 + bisect_left(newlines, i)}: {reason}")

    while True:
        i = SPACE.match(data, i).end()
        if i == len(data):
            break
        token = data[i:i + 1]
        if token == b"(":
            if stack:
                if stack[-1][0] is None:
                    fail("empty sequence before subtree")
                stack[-1][1] = True
            else:
                games.append([])
            stack.append([None, False])
            i += 1
        elif token == b")":
            if not stack or stack[-1][0] is None:
                fail("unmatched ')' or empty tree")
            stack.pop()
            i += 1
        elif token == b";":
            if not stack or stack[-1][1]:
                fail("node outside a sequence or following a subtree")
            game = games[-1]
            parent = stack[-1][0]
            if parent is None and len(stack) > 1:
                parent = stack[-2][0]
            node = Node(len(game) + 1, parent, i, 1 + bisect_left(newlines, i))
            if parent is not None:
                game[parent - 1].children.append(node.id)
            game.append(node)
            stack[-1][0] = node.id
            i = SPACE.match(data, i + 1).end()
            while name := IDENT.match(data, i):
                key = name.group().decode("ascii")
                if key in node.values:
                    node.duplicate = key
                values = node.values.setdefault(key, [])
                i = SPACE.match(data, name.end()).end()
                if data[i:i + 1] != b"[":
                    fail(f"{key} missing '['")
                while data[i:i + 1] == b"[":
                    start = i + 1
                    i = start
                    while True:
                        marker = DELIM.search(data, i)
                        if marker is None:
                            i = len(data)
                            fail("unterminated property value")
                        if marker.group() == b"]":
                            values.append(data[start:marker.start()])
                            i = SPACE.match(data, marker.end()).end()
                            break
                        i = marker.end() + 1
            node.end = i
        else:
            fail(f"unexpected {token!r}")
    if stack:
        fail("unclosed game tree")
    if not games:
        fail("empty collection")
    return games


SIMPLE_TEXT = set("AN BR BT CA CP DT EV GN N ON OT PB PC PW RE RO RU SO US WR WT".split())
TEXT = {"C", "GC"}


def decode(values, codec):
    def text(key, raw):
        def unescape(match):
            escaped = match[1]
            if escaped is None:
                return b"\\n"
            if escaped.startswith((b"\\r", b"\\n")):
                return b""
            return escaped
        value = VALUE_TOKEN.sub(unescape, raw).decode(codec)
        if key in SIMPLE_TEXT or key in TEXT:
            value = re.sub(r"[\t\v\f]", " ", value)
            if key in SIMPLE_TEXT:
                value = value.replace("\n", " ")
        return value
    return {key: [text(key, v) for v in entries] for key, entries in values.items()}
