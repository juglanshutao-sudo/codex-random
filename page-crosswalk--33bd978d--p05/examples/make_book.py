"""Make the original demo EPUB, including a proofing version with editorial mistakes."""
import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

XHTML = 'xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"'
CONTAINER = """<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
<rootfiles><rootfile full-path="Book/publication.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""
PACKAGE = """<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:example:field-notes</dc:identifier>
<dc:title>Field Notes on Tides</dc:title><dc:language>en</dc:language>
<meta property="dcterms:modified">2026-01-01T00:00:00Z</meta>
<meta property="pageBreakSource">Field Notes, handout edition A</meta></metadata>
<manifest><item id="nav" properties="nav" href="nav/pages.xhtml" media-type="application/xhtml+xml"/>
<item id="intro" href="text/Opening.xhtml" media-type="application/xhtml+xml"/>
<item id="bay" href="text/Bay%20%231.xhtml" media-type="application/xhtml+xml"/></manifest>
<spine><itemref idref="intro"/><itemref idref="bay"/></spine></package>"""


def xhtml(title, body):
    return f'<html {XHTML} xml:lang="en"><head><title>{title}</title></head><body>{body}</body></html>'


def files(faults=False):
    intro = xhtml("Opening", """<h1>Opening</h1><span role="doc-pagebreak" id="iv" aria-label="iv"/>
<p id="preface">Walk the shore at the same hour each day.</p>""")
    chapter = """<h1>Bay measurements</h1><span epub:type="pagebreak" id="p1" title="1"/>
<p id="gauge">Record the depth at the gauge.</p><span role="doc-pagebreak" id="p2" aria-label="2"/>
<p id="tide">Compare the second measurement.</p>"""
    href = "../text/Bay%20%231.xhtml"
    items = [("iv", "../text/Opening.xhtml#iv"), ("1", href + "#p1"), ("2", href + "#p2")]
    if faults:
        chapter += '<span epub:type="pagebreak" id="p3" title="3"/><p id="extra">Field note.</p>'
        items = [("iv", "../text/Opening.xhtml#iv"), ("1", href + "#p1"), ("1", href + "#p2"),
                 ("4", href + "#gone"), ("plate", href + "#extra")]
    links = "".join(f'<li><a href="{ref}">{label}</a></li>' for label, ref in items)
    nav = xhtml("Navigation", f'''<nav epub:type="toc"><h1>Contents</h1><ol>
<li><a href="../text/Opening.xhtml">Opening</a></li><li><a href="{href}">Bay measurements</a></li>
</ol></nav><nav epub:type="page-list" hidden="hidden"><h2>Pages</h2><ol>{links}</ol></nav>''')
    return {"META-INF/container.xml": CONTAINER, "Book/publication.opf": PACKAGE,
            "Book/nav/pages.xhtml": nav, "Book/text/Opening.xhtml": intro,
            "Book/text/Bay #1.xhtml": xhtml("Bay measurements", chapter)}


def write(path, members):
    with ZipFile(path, "w", ZIP_DEFLATED) as book:
        book.writestr("mimetype", "application/epub+zip", compress_type=ZIP_STORED)
        for name, value in members.items():
            book.writestr(name, value)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--faults", action="store_true", help="Include five kinds of editorial disagreement")
    args = parser.parse_args()
    write(args.output, files(args.faults))
