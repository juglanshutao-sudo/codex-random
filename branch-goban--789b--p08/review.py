"""Replay each node from its own parent and retain the first failing ancestor."""
from dataclasses import dataclass, field
import codecs
import re

from rules import Fault, Position
from sgftree import decode

SETUP = {"AB", "AW", "AE", "PL"}
ROOT = {"FF", "GM", "SZ", "CA", "AP", "ST"}


def one(props, key, default=None):
    values = props.get(key, [default])
    if len(values) != 1:
        raise Fault("cardinality", f"{key} requires exactly one value")
    return values[0]


def dimensions(props):
    if one(props, "FF") != "4" or one(props, "GM", "1") != "1":
        raise Fault("format", "expected explicit FF[4] and Go GM[1] (default)")
    size = one(props, "SZ", "19")
    if not re.fullmatch(r"[0-9]{1,2}(:[0-9]{1,2})?", size):
        raise Fault("size", f"invalid SZ[{size}]")
    dimensions = list(map(int, size.split(":")))
    if not all(1 <= d <= 52 for d in dimensions):
        raise Fault("size", f"size outside 1..52: {size}")
    return dimensions[0], dimensions[-1]


@dataclass
class Result:
    node: object
    props: dict = field(default_factory=dict)
    pos: Position | None = None
    action: str = "annotation"
    captured: list = field(default_factory=list)
    error: str | None = None
    detail: str | None = None
    cause: int | None = None
    warnings: list = field(default_factory=list)


def replay(nodes):
    results = []
    codec = "iso8859-1"
    for node in nodes:
        parent = results[node.parent - 1] if node.parent else None
        r = Result(node)
        results.append(r)
        if parent and parent.error:
            r.error, r.cause = "blocked", parent.cause
            r.detail = f"ancestor #{r.cause} failed"
            continue
        try:
            if parent is None:
                raw_charset = one(node.values, "CA", b"ISO-8859-1")
                try:
                    declared = raw_charset.decode("ascii")
                    if not declared.isprintable():
                        raise ValueError("control character in charset name")
                    codec = codecs.lookup(declared).name
                except (LookupError, ValueError) as err:
                    raise Fault("encoding", "unrecognized CA encoding") from err
                if codec not in {"utf-8", "iso8859-1", "ascii"}:
                    raise Fault("encoding", f"unsupported CA[{declared}]")
            r.props = decode(node.values, codec)
            p = r.props
            if node.duplicate:
                raise Fault("duplicate", f"repeated property {node.duplicate}")
            if parent and p.keys() & ROOT:
                raise Fault("root_property", "root-only property below root")
            pos = parent.pos if parent else Position.empty(*dimensions(p))
            colors = p.keys() & {"B", "W"}
            if len(colors) > 1 or (colors and p.keys() & SETUP):
                raise Fault("mixed_node", "cannot mix moves or move and setup")
            if "KO" in p and not colors:
                raise Fault("ko_property", "KO annotation without a move")
            if colors:
                color = next(iter(colors))
                token = one(p, color)
                is_pass = not token or (token == "tt" and max(pos.width, pos.height) <= 19)
                r.action = f"{color} " + ("pass" if is_pass else token)
                if color != pos.next_player:
                    r.warnings.append(f"expected {pos.next_player}; SGF explicitly plays {color}")
                r.pos, r.captured = pos.play(color, token)
            elif p.keys() & SETUP:
                r.action = "setup"
                r.pos = pos.setup(p)
            else:
                r.pos = pos
        except Fault as err:
            r.error, r.detail, r.cause = err.code, str(err), node.id
        except UnicodeError as err:
            r.error, r.detail, r.cause = "encoding", str(err), node.id
    return results


def history(game, n):
    result = []
    while n is not None:
        result.append(game[n - 1])
        n = result[-1].node.parent
    return list(reversed(result))


def choose(game, selector):
    if selector.startswith("#"):
        num = selector[1:]
        if num.isascii() and num.isdecimal() and len(num) < 10 and 1 <= int(num) <= len(game):
            return int(num)
        raise ValueError(f"unknown node {selector}")
    choices = [] if selector == "main" else selector.split(".")
    at = game[0].node
    i = 0
    while at.children:
        index = 0
        if len(at.children) > 1 and i < len(choices):
            choice = choices[i]
            if not re.fullmatch(r"[1-9][0-9]{0,8}", choice) or int(choice) > len(at.children):
                raise ValueError(f"node #{at.id} has choices 1..{len(at.children)}, got {choice!r}")
            index = int(choice) - 1
            i += 1
        at = game[at.children[index] - 1].node
    if i != len(choices):
        raise ValueError("variation path has unused choices after final fork")
    return at.id
