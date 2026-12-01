"""Read-only EPUB CFI point resolution for local XML elements and text offsets."""
from dataclasses import dataclass
import re


class UnsupportedCFI(ValueError):
    """The syntax uses a CFI feature outside the supported point subset."""


class InvalidCFI(ValueError):
    """A supported CFI point fails to resolve or contains a failing assertion."""


@dataclass(frozen=True)
class Point:
    element: object
    steps: tuple
    text_slot: int | None = None
    utf16_offset: int | None = None


STEP = re.compile(r"/([1-9][0-9]*)(?:\[([^\[\]\^;,]+)\])?")
OFFSET = re.compile(r":(0|[1-9][0-9]*)(?:\[([^\[\]\^;,]*),([^\[\]\^;,]*)\])?")
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"


def parts(fragment):
    if not fragment.startswith("epubcfi(") or not fragment.endswith(")"):
        raise InvalidCFI("Malformed EPUB CFI wrapper")
    path = fragment[8:-1]
    if not path or path.count("!") > 1 or "^" in path:
        raise UnsupportedCFI("Only simple point CFIs with one optional package indirection are supported")
    return path.split("!")


def point(root, path):
    node = root
    cursor = 0
    steps = []
    while cursor < len(path):
        match = STEP.match(path, cursor)
        if not match:
            raise UnsupportedCFI("Unsupported CFI step, assertion, range or coordinate")
        step = int(match[1])
        assertion = match[2]
        cursor = match.end()
        steps.append(step)
        if step % 2 == 0:
            child = step // 2 - 1
            if child >= len(node):
                raise InvalidCFI(f"CFI child step /{step} is outside its parent")
            node = node[child]
            if assertion and assertion not in (node.get("id"), node.get(XML_ID)):
                raise InvalidCFI(f"CFI ID assertion {assertion!r} does not match its element")
            continue
        offset = OFFSET.fullmatch(path[cursor:])
        if not offset or assertion:
            raise UnsupportedCFI("Text CFI requires a terminal UTF-16 character offset")
        slot = (step - 1) // 2
        if slot > len(node):
            raise InvalidCFI("CFI text step is outside its parent")
        value = (node.text if slot == 0 else node[slot-1].tail) or ""
        encoded = value.encode("utf-16-le")
        units = int(offset[1])
        if units > len(encoded) // 2:
            raise InvalidCFI("CFI character offset exceeds the text node")
        if offset[2] is not None:
            left, right = encoded[:2*units], encoded[2*units:]
            if not left.endswith(offset[2].encode("utf-16-le")) or not right.startswith(offset[3].encode("utf-16-le")):
                raise InvalidCFI("CFI text assertion does not match the declared point")
        return Point(node, tuple(steps) + (units,), slot, units)
    if not steps:
        raise InvalidCFI("CFI path requires at least one step")
    return Point(node, tuple(steps))
