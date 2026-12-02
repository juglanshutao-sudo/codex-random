"""V0: can real TOC labels be distinguished by anchors in the same file?"""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import posixpath

sample = Path(__file__).resolve().parents[1] / 'examples/childrens-literature.epub'
with ZipFile(sample) as book:
    package = ET.fromstring(book.read("META-INF/container.xml")).find(".//{*}rootfile").get('full-path')
    opf = ET.fromstring(book.read(package))
    nav_item = next(item for item in opf.findall(".//{*}item") if "nav" in item.get("properties", "").split())
    navfile = posixpath.join(posixpath.dirname(package), nav_item.get("href"))
    nav = ET.fromstring(book.read(navfile))
    toc = next(e for e in nav.findall("./{*}body//{*}nav") if 'toc' in e.get("{http://www.idpf.org/2007/ops}type", "").split())
    anchors = toc.findall(".//{*}a")
    files = {}
    resolved = []
    for anchor in anchors:
        name, _, fragment = anchor.get('href').partition('#')
        path = posixpath.join(posixpath.dirname(navfile), name)
        if path not in files:
            files[path] = {e.get('id') for e in ET.fromstring(book.read(path)).iter()}
        resolved.append(not fragment or fragment in files[path])
    print("package", package, "nav", navfile)
    print("toc links", len(anchors), "target documents", len(files), "resolved", sum(resolved))
    print("first and last", anchors[0].get('href'), anchors[-1].get('href'))
    assert all(resolved) and len(anchors) > len(files)
