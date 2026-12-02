"""Independent small experiment: two known callers, one changed return edge."""
from pathlib import Path
from urllib.parse import unquote, urljoin
from xml.etree import ElementTree as ET
from zipfile import ZipFile

book = Path(__file__).resolve().parents[1] / "examples/workshop.epub"
note = "EPUB/notes/field notes.xhtml"
callers = ["EPUB/text/harbour.xhtml#tide-a", "EPUB/text/survey.xhtml#tide-b"]
with ZipFile(book) as z:
    raw = z.read(note).decode()
    for source in callers:
        doc, anchor = source.split("#")
        target = ET.fromstring(z.read(doc)).find(f".//*[@id='{anchor}']").attrib["href"]
        assert unquote(urljoin(doc, target)) == note + "#marée"
for label, body, expected in [
    ("original", raw, [True, False]),
    ("redirect", raw.replace("harbour.xhtml#tide-a", "survey.xhtml#tide-b"), [False, True]),
]:
    footnote = ET.fromstring(body).find(".//*[@id='marée']")
    targets = {unquote(urljoin(note, a.attrib["href"])) for a in footnote.iter()
               if a.get("role") == "doc-backlink"}
    result = [source in targets for source in callers]
    print(label, "returned to first / second =", result)
    assert result == expected
