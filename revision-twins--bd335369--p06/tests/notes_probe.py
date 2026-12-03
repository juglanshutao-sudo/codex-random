"""Trace real Writer notes back to their main-story references, then test refusals."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from verify import BASE, cli, pandoc
from workflow_probe import render

SOURCE = BASE / "examples/harbor-notes.docx"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def rewrite(source, target, replacements, renames=None):
    renames = renames or {}
    with ZipFile(source) as archive, ZipFile(target, "w") as out:
        for name in archive.namelist():
            data = archive.read(name)
            for old, new in replacements.get(name, []):
                assert old in data, (old, name)
                data = data.replace(old, new, 1)
            out.writestr(renames.get(name, name), data)


def refusals(work):
    note = "word/footnotes.xml"
    document = "word/document.xml"
    cases = [
        ("separator", note, b'<w:footnote w:id="2">', b'<w:footnote w:id="2" w:type="separator">', "special note"),
        ("duplicate", note, b'<w:footnote w:id="2">', b'<w:footnote w:id="00">', "duplicate note ID"),
        ("orphan", document, b'<w:footnoteReference w:id="2"/>', b'<w:footnoteReference w:id="17"/>', "no body reference"),
        ("anchor change", document, b'<w:footnoteReference w:id="2"/></w:r>',
         b'</w:r><w:ins w:id="80" w:author="A"><w:r><w:footnoteReference w:id="2"/></w:r></w:ins>', "unsupported run content"),
        ("paragraph mark", note, b'<w:bidi w:val="0"/><w:rPr></w:rPr>',
         b'<w:bidi w:val="0"/><w:rPr><w:del w:id="42" w:author="M"/></w:rPr>',
         "outside supported paragraph text"),
    ]
    for i, (label, part, needle, replacement, expected) in enumerate(cases):
        source, out = work / f"bad-{i}.docx", work / f"bad-{i}"
        rewrite(SOURCE, source, {part: [(needle, replacement)]})
        r = cli(source, out)
        assert r.returncode == 2 and expected in r.stderr and not out.exists(), r.stderr
        print(label, r.stderr.strip(), "no delivery")


def probe():
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        delivery = work / "delivery"
        result = cli(SOURCE, delivery)
        assert result.returncode == 0, result.stderr
        rows = json.loads((delivery / "changes.json").read_text())["changes"]
        assert len(rows) == 4
        for row in rows:
            note = row["note"]
            assert note["id"] == "2"
            ref, = note["references"]
            expected_para = 2 if note["kind"] == "footnote" else 3
            assert ref["paragraph"] == expected_para and ref["part"] == "word/document.xml"
            assert ref["path"].endswith(f'w:{note["kind"]}Reference[1]')
            print(note["kind"], note["id"], row["type"], repr(row["text"]), "body paragraph", ref["paragraph"])
        docs = [delivery / (mode + "ed.docx") for mode in ("accept", "reject")]
        pdf_texts = render(docs, work)
        for mode, doc, pdf_text, pier, year in zip(("accept", "reject"), docs, pdf_texts,
                                                    ("Pier B", "Pier A"), ("2025", "2022")):
            plain = pandoc(SOURCE, mode)
            assert plain == pandoc(doc, "accept")
            text = " ".join(pdf_text.split())
            assert pier in text and year in text, text
            print(mode, "LibreOffice PDF:", text)
            with ZipFile(SOURCE) as source, ZipFile(doc) as output:
                names = source.namelist()
                assert names == output.namelist()
                changed = {name for name in names if source.read(name) != output.read(name)}
                assert changed == {"word/footnotes.xml", "word/endnotes.xml"}
                for name in changed:
                    old, new = ET.fromstring(source.read(name)), ET.fromstring(output.read(name))
                    for special in old.findall("*[@"+W+"type]"):
                        kind = special.get(W+"type")
                        match = new.find("*[@"+W+"type='"+kind+"']")
                        assert ET.tostring(special) == ET.tostring(match)
            repeated = work / mode
            assert cli(doc, repeated).returncode == 0
            assert json.loads((repeated / "changes.json").read_text())["revision_count"] == 0
        # OPC associates a note part by relationship target, not by its conventional filename.
        old = b'footnotes.xml'
        new = b'editor-notes.xml'
        moved = work / "custom-notes.docx"
        rewrite(SOURCE, moved, {"[Content_Types].xml": [(old, new)],
                               "word/_rels/document.xml.rels": [(old, new)]},
                {"word/footnotes.xml": "word/editor-notes.xml"})
        out = work / "moved"
        r = cli(moved, out)
        assert r.returncode == 0, r.stderr
        assert any(e["part"] == "word/editor-notes.xml" for e in json.loads((out / "changes.json").read_text())["changes"])
        print("custom note part name resolved; only note XML changed; separators and anchors preserved")
        refusals(work)


if __name__ == "__main__":
    probe()
