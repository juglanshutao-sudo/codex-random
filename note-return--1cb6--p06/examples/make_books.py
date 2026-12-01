"""Rebuild the two original, editable EPUB fixtures using only the standard library."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

HERE = Path(__file__).parent
CH1 = "EPUB/text/harbour.xhtml"
CH2 = "EPUB/text/survey.xhtml"
NOTES = "EPUB/notes/field notes.xhtml"
OPF = "EPUB/publication.opf"
CONTAINER = """<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
<rootfiles><rootfile full-path="EPUB/publication.opf" media-type="application/oebps-package+xml"/></rootfiles></container>"""
PACKAGE = """<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>The Harbour Survey</dc:title>
<dc:identifier id="uid">urn:uuid:565e0e45-fe76-4106-b511-255ccd63b379</dc:identifier><dc:language>en</dc:language>
<meta property="dcterms:modified">2025-02-22T00:00:00Z</meta></metadata>
<manifest><item id="m" href="nav.xhtml" properties="nav" media-type="application/xhtml+xml"/>
<item id="n" href="notes/field%20notes.xhtml" media-type="application/xhtml+xml"/>
<item id="s" href="text/survey.xhtml" media-type="application/xhtml+xml"/>
<item id="h" href="text/harbour.xhtml" media-type="application/xhtml+xml"/></manifest>
<spine><itemref idref="h"/><itemref idref="s"/><itemref idref="n"/></spine></package>"""

def page(title, body):
    return f'''<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en" xml:lang="en">
<head><title>{title}</title></head><body>{body}</body></html>'''

def contents(repaired=False):
    prefix = "../notes/field%20notes.xhtml#"
    harbour = page("Crossing the harbour", f"""
<h1>Crossing the harbour</h1>
<p>The harbour master's tide table starts at dawn.<a id="tide-a" role="doc-noteref" href="{prefix}mar%C3%A9e">1</a></p>
<p>We passed the lead buoy<a id="buoy" epub:type="noteref" href="{prefix}blue">2</a>
and lowered the sounding line.<a id="line" epub:type="noteref" href="{prefix}rope">3</a></p>""")
    chart_id = "chart" if repaired else "discarded"
    survey = page("Survey on the bank", f"""
<h1>Survey on the bank</h1>
<p>The same tide table applied across the bank.<a id="tide-b" epub:type="noteref" href="{prefix}mar%C3%A9e">1</a></p>
<p>A small mark on the chart<a id="chart" epub:type="noteref" href="{prefix}{chart_id}">4</a>
showed where the section began.<a id="local" role="doc-noteref" href="#station">5</a></p>
<aside id="station" role="doc-footnote"><p>The survey station lay just above the beach.
<a href="#local">Return to the station reference</a></p></aside>""")
    shared = '<a role="doc-backlink" href="../text/survey.xhtml#tide-b">Second reference</a>' if repaired else ''
    buoy = "buoy" if repaired else "line"
    rope = '<a role="doc-backlink" href="../text/harbour.xhtml#line">Return</a>' if repaired else ''
    notes = page("Field notes", f"""
<h1>Field notes</h1>
<aside id="marée" epub:type="footnote"><p>The table records water heights above the old quay datum.
<a role="doc-backlink" href="../text/harbour.xhtml#tide-a">First reference</a> {shared}</p></aside>
<aside id="blue" role="doc-footnote"><p>The buoy was painted blue.
<a role="doc-backlink" href="../text/harbour.xhtml#{buoy}">Return to buoy reference</a></p></aside>
<aside id="rope" epub:type="footnote"><p>The sounding line had knots at one-fathom intervals. {rope}</p></aside>
<aside id="chart" epub:type="footnote"><p>The original chart uses the old station mark.
<a role="doc-backlink" href="../text/survey.xhtml#chart">Return</a></p></aside>""")
    nav = page("Contents", """<nav epub:type="toc"><h1>Contents</h1><ol>
<li><a href="text/harbour.xhtml">Crossing the harbour</a></li><li><a href="text/survey.xhtml">Survey on the bank</a></li>
<li><a href="notes/field%20notes.xhtml">Field notes</a></li></ol></nav>""")
    return {"mimetype":"application/epub+zip", "META-INF/container.xml":CONTAINER,
            OPF:PACKAGE, "EPUB/nav.xhtml":nav, NOTES:notes, CH2:survey, CH1:harbour}

def write(path, parts):
    with ZipFile(path, 'w') as out:
        for name, data in parts.items():
            info = ZipInfo(name, (2025, 2, 22, 0, 0, 0))
            info.compress_type = ZIP_STORED if name == "mimetype" else ZIP_DEFLATED
            out.writestr(info, data.encode("utf-8"))

if __name__ == "__main__":
    for name, repaired in [("workshop", False), ("corrected", True)]:
        write(HERE / (name + ".epub"), contents(repaired))
