"""Read an explicit ASC CDL collection and extract standalone corrections."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import math
import re
from xml.dom import Node, XMLNS_NAMESPACE, XML_NAMESPACE
from xml.dom.expatbuilder import ExpatBuilderNS
from xml.parsers.expat import ExpatError

ASC_NAMESPACES = {None, "urn:ASC:CDL:v1.01", "urn:ASC:CDL:v1.2"}
DECIMAL_TOKEN = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?\Z")
TEXT = {Node.TEXT_NODE, Node.CDATA_SECTION_NODE}


class ParcelError(ValueError):
    """An input or output cannot meet the handoff contract."""


class CollectionParser(ExpatBuilderNS):
    def start_doctype_decl_handler(self, *args):
        raise ParcelError("DOCTYPE is outside the exchange profile")


def elements(node):
    return [child for child in node.childNodes if child.nodeType == Node.ELEMENT_NODE]


def single(parent, name):
    children = elements(parent)
    for child in children:
        if child.tagName == name and child.namespaceURI != parent.namespaceURI:
            raise ParcelError(f"foreign unprefixed {name} is ambiguous for CDL readers; prefix the vendor element")
    matches = [child for child in children
               if child.namespaceURI == parent.namespaceURI and child.localName == name]
    if len(matches) != 1:
        raise ParcelError(f"{parent.localName} requires one {name}, found {len(matches)}")
    return matches[0]


def tokens(parent, name, count):
    node = single(parent, name)
    if elements(node):
        raise ParcelError(f"{name} requires plain numeric text")
    raw = "".join(child.data for child in node.childNodes if child.nodeType in TEXT)
    stripped = raw.strip(" \t\r\n")
    parts = re.split(r"[ \t\r\n]+", stripped) if stripped else []
    if len(parts) != count:
        raise ParcelError(f"{name} requires {count} values, found {len(parts)}")
    for part in parts:
        if not DECIMAL_TOKEN.fullmatch(part):
            raise ParcelError(f"{name} has invalid decimal {part!r}")
        try:
            value = Decimal(part)
            as_double = float(value)
        except (InvalidOperation, OverflowError, ValueError):
            raise ParcelError(f"{name} has an unrepresentable value {part!r}") from None
        if not math.isfinite(as_double) or (as_double == 0 and value != 0):
            raise ParcelError(f"{name} is outside finite double range: {part!r}")
        if name == "Power" and value <= 0:
            raise ParcelError("Power must be positive")
        if name in {"Slope", "Saturation"} and value < 0:
            raise ParcelError(f"{name} must be non-negative")
    return parts


ASC_ELEMENTS = {"ColorCorrection", "SOPNode", "Slope", "Offset", "Power", "SatNode",
                "Saturation", "Description", "InputDescription", "ViewingDescription"}


def normalize_core(node, asc_uri, source_default="", output_default=""):
    """Use unprefixed CDL names for OCIO and restore vendor namespace context."""
    if node.hasAttribute("xmlns"):
        source_default = output_default = node.getAttribute("xmlns")
    is_core = node.namespaceURI == asc_uri and node.localName in ASC_ELEMENTS
    desired_default = (asc_uri or "") if is_core else source_default
    if desired_default != output_default:
        node.setAttributeNS(XMLNS_NAMESPACE, "xmlns", desired_default)
    if is_core:
        if node.prefix:
            node.ownerDocument.renameNode(node, asc_uri, node.localName)
        for child in elements(node):
            normalize_core(child, asc_uri, source_default, desired_default)


def standalone(node, *, correction=False):
    """Bring inherited namespaces and XML attributes into a detached subtree."""
    copy = node.cloneNode(True)
    parent = node.parentNode
    while parent.nodeType == Node.ELEMENT_NODE:
        for attr in parent.attributes.values():
            if (attr.namespaceURI in {XMLNS_NAMESPACE, XML_NAMESPACE}
                    and not copy.hasAttribute(attr.name)):
                copy.setAttributeNS(attr.namespaceURI, attr.name, attr.value)
        parent = parent.parentNode
    if correction:
        normalize_core(copy, node.namespaceURI)
    return copy.toxml()


@dataclass
class Grade:
    xml: bytes
    values: dict


@dataclass
class Collection:
    grades: dict
    metadata: list

    def select(self, grade_id):
        try:
            return self.grades[grade_id]
        except KeyError:
            raise ParcelError(f"unknown grade ID {grade_id!r}") from None


def parse_root(data, name):
    try:
        root = CollectionParser().parseString(data).documentElement
    except (ExpatError, LookupError, UnicodeError) as exc:
        raise ParcelError(f"invalid XML: {exc}") from None
    if root.localName != name or root.namespaceURI not in ASC_NAMESPACES:
        raise ParcelError(f"expected {name} with supported ASC namespace")
    return root


def correction_info(node):
    grade_id = node.getAttribute("id")
    if not grade_id.strip() or grade_id != grade_id.strip():
        raise ParcelError("each ColorCorrection needs a nonblank ID without edge spaces")
    try:
        sop, sat = single(node, "SOPNode"), single(node, "SatNode")
        values = {name: tokens(sop, name, 3) for name in ("Slope", "Offset", "Power")}
        values["Saturation"] = tokens(sat, "Saturation", 1)
    except ParcelError as exc:
        raise ParcelError(f"grade {grade_id!r}: {exc}") from None
    return grade_id, values


def read_collection(data):
    root = parse_root(data, "ColorCorrectionCollection")
    grades, metadata = {}, []
    for child in elements(root):
        if child.localName != "ColorCorrection" or child.namespaceURI != root.namespaceURI:
            if child.namespaceURI == root.namespaceURI and child.localName not in {
                    "Description", "InputDescription", "ViewingDescription"}:
                raise ParcelError(f"unsupported collection element {child.tagName!r}")
            metadata.append(standalone(child))
            continue
        grade_id, values = correction_info(child)
        if grade_id in grades:
            raise ParcelError(f"duplicate grade ID {grade_id!r}")
        xml = ('<?xml version="1.0" encoding="UTF-8"?>\n' + standalone(child, correction=True) + "\n").encode()
        grades[grade_id] = Grade(xml, values)
    if not grades:
        raise ParcelError("collection contains no corrections")
    return Collection(grades, metadata)
