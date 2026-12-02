"""Independent, fixed oracle for the IDPF 20230704 Children's Literature sample."""
import hashlib
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

path = Path(sys.argv[1])
digest = hashlib.sha256(path.read_bytes()).hexdigest()
assert digest == "191d14d07bcaefde647e494256f73d789f265c8edc46c404320641b23c86b76a"
sem = "{http://www.idpf.org/2007/ops}type"
with ZipFile(path) as book:
    nav = ET.fromstring(book.read("EPUB/nav.xhtml"))
    section = ET.fromstring(book.read("EPUB/s04.xhtml"))
    pages = next(n for n in nav.iter() if n.get(sem) == "page-list")
    links = [(str(a.text), a.get("href")) for a in pages.findall(".//{*}a")]
    markers = [(n.get("title"), "s04.xhtml#" + n.get("id")) for n in section.iter()
               if n.get(sem) == "pagebreak"]
assert links == markers == [(str(p), "s04.xhtml#Page_" + str(p)) for p in range(169, 261)]
print(json.dumps({"sha256": digest, "verified_pairs": len(links), "first": links[0], "last": links[-1]}))
