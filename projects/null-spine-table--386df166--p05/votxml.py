"""Read VOTable metadata and incrementally spool a single inline stream."""
import base64
import binascii
from contextlib import nullcontext
from xml.etree import ElementTree as ET
from xml.parsers import expat

from binary2 import FormatError

NAMESPACE = "http://www.ivoa.net/xml/VOTable/v1.3"


def ordinal(selector):
    if selector and selector.startswith("#") and selector[1:].isascii() and selector[1:].isdigit():
        return int(selector[1:])
    return None


class Base64Sink:
    def __init__(self, output):
        self.output = output
        self.remainder = b""
        self.padded = False

    def feed(self, text):
        try:
            data = b"".join(text.encode("ascii").split())
        except UnicodeError as exc:
            raise FormatError("non-ASCII text in base64 STREAM") from exc
        if not data:
            return
        if self.padded:
            raise FormatError("data after final base64 padding")
        data = self.remainder + data
        end = len(data) - len(data) % 4
        complete, self.remainder = data[:end], data[end:]
        if b"=" in complete:
            if self.remainder:
                raise FormatError("data after final base64 padding")
            self.padded = True
        try:
            self.output.write(base64.b64decode(complete, validate=True))
        except binascii.Error as exc:
            raise FormatError(f"invalid base64 STREAM: {exc}") from exc

    def finish(self):
        if self.remainder:
            raise FormatError("incomplete final base64 quartet")


class Survey:
    """Retain schema elements only. Ignore cell content in other tables."""
    def __init__(self, selector, output):
        self.selector = selector
        self.output = output
        self.tables = []
        self.active = None
        self.tags = []
        self.depth = 0
        self.prefix = ""
        self.is_candidate = False
        self.sink = None
        self.captured = False

    def start(self, tag, attrs):
        if self.sink is not None:
            raise FormatError("unexpected element inside base64 STREAM")
        if not self.tags:
            ns, _, local = tag.rpartition("}")
            if local != "VOTABLE" or ns not in ("", NAMESPACE):
                raise FormatError("expected VOTable 1.3–1.5 document")
            if attrs.get("version", "1.5") not in ("1.3", "1.4", "1.5"):
                raise FormatError(f"unsupported VOTable version {attrs['version']!r}")
            self.prefix = ns + "}" if ns else ""
        local = tag.removeprefix(self.prefix) if self.prefix else tag
        # Distinguish an unqualified tag in a namespaced document.
        if self.prefix and not tag.startswith(self.prefix):
            local = "foreign:" + tag
        self.tags.append(local)
        if local == "TABLE" and len(self.tags) >= 3 and all(t == "RESOURCE" for t in self.tags[1:-1]):
            self.depth = len(self.tags)
            self.active = ET.Element("TABLE", attrs)
            self.tables.append(self.active)
            i = len(self.tables)
            index = ordinal(self.selector)
            if self.selector is None:
                match = i == 1
            elif index is not None:
                match = i == index
            else:
                match = self.selector in (attrs.get("ID"), attrs.get("name"))
            self.is_candidate = self.output is not None and match and not self.captured
            return
        if self.active is None:
            return
        trail = self.tags[self.depth:]
        if trail == ["FIELD"] or trail == ["DATA"]:
            ET.SubElement(self.active, local, attrs)
        elif trail == ["FIELD","VALUES"]:
            ET.SubElement(self.active[-1], local, attrs)
        elif len(trail) == 2 and trail[0] == "DATA":
            ET.SubElement(self.active[-1], local, attrs)
        elif trail == ["DATA","BINARY2","STREAM"]:
            ET.SubElement(self.active[-1][-1], local, attrs)
            if self.is_candidate and not self.captured and inline(attrs):
                self.sink = Base64Sink(self.output)
                self.captured = True

    def end(self, tag):
        if self.sink is not None and self.tags[self.depth:] == ["DATA","BINARY2","STREAM"]:
            self.sink.finish()
            self.sink = None
        if self.active is not None and len(self.tags) == self.depth:
            self.active = None
            self.is_candidate = False
        self.tags.pop()

    def data(self, text):
        if self.sink is not None:
            self.sink.feed(text)


def inline(attrs):
    return attrs.get("encoding") == "base64" and not any(
        key.rsplit("}", 1)[-1] == "href" for key in attrs
    )


def read_metadata(path, selector, output):
    survey = Survey(selector, output)
    parser = expat.ParserCreate(namespace_separator="}")
    parser.StartElementHandler = survey.start
    parser.EndElementHandler = survey.end
    parser.CharacterDataHandler = survey.data

    def reject_dtd(*args):
        raise FormatError("DTD declarations are unsupported")

    parser.StartDoctypeDeclHandler = reject_dtd
    source = nullcontext(path) if hasattr(path, "read") else open(path, "rb")
    try:
        with source as stream:
            while block := stream.read(65536):
                parser.Parse(block, False)
            parser.Parse(b"", True)
    except expat.ExpatError as exc:
        raise FormatError(f"XML: {exc}") from exc
    return survey.tables
