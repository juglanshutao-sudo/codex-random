"""Use new, independent content edits to inspect pickup actions and draft locators."""
import csv
import hashlib
import json
import platform
import posixpath
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

root = Path(sys.argv[1]).resolve()
x = "{http://www.w3.org/1999/xhtml}"
print("Python", platform.python_version())
def run(old,new,out):
    p = subprocess.run([sys.executable,"-B",str(root/"retake.py"),old,new,out],text=True,capture_output=True)
    print("migrate exit", p.returncode, p.stdout.strip(),p.stderr.strip())
    assert p.returncode==0
    return json.loads((out/"report.json").read_text())
def show_rows(name,rows):
    print(name, [(r["target"],r["action"],r["text"]) for r in rows])
with tempfile.TemporaryDirectory() as folder:
    t=Path(folder)
    old,new=[root/"examples"/s for s in ("narrated.epub","revised.epub")]
    r=run(old,new,t/"first")
    assert r['old_sha256']==hashlib.sha256(old.read_bytes()).hexdigest()
    assert r['new_sha256']==hashlib.sha256(new.read_bytes()).hexdigest()
    with ZipFile(t/"first/draft.epub") as book:
        smils=[s for s in book.namelist() if s.endswith(".smil")]
        for f in smils:
            for el in ET.fromstring(book.read(f)).iter("{http://www.w3.org/ns/SMIL}audio"):
                audio=posixpath.normpath(posixpath.join(posixpath.dirname(f),el.get("src")))
                with ZipFile(old) as orig:
                    assert any(orig.read(v)==book.read(audio) for v in orig.namelist() if v.endswith(".mp3"))
    print("Original pickup/copy",r["counts"],r["reused_seconds"],"SMIL",len(smils))
    with ZipFile(new) as src, ZipFile(t/"edited.epub","w") as dest:
        for info in src.infolist():
            raw=src.read(info)
            if info.filename=="EPUB/revised-1.xhtml":
                # lang intentionally changes a word's requested pronunciation only.
                raw=raw.replace(b"Watch the blue flag.",b'Watch the <span xml:lang="fr">blue</span> flag.')
            if info.filename=="EPUB/revised-2.xhtml":
                raw=raw[:raw.index(b"<body>")]+b"<body><p>Fresh independent narration.</p></body></html>"
            dest.writestr(info,raw)
    changed=run(old,t/"edited.epub",t/"second")
    target=next(v for v in changed["segments"] if v["text"]=="Watch the blue flag.")
    fresh=next(v for v in changed["segments"] if v["text"]=="Fresh independent narration.")
    show_rows("probe", [target, fresh])
    file,frag=fresh["target"].split("#",1)
    with ZipFile(t/"second/draft.epub") as draft:
        ids={e.get("id") for e in ET.fromstring(draft.read(file)).iter()}
        print("new, entirely unvoiced chapter pickup locator found in draft:", frag in ids)
    with (t/"second/pickup.csv").open(encoding="utf-8-sig",newline="") as stream:
        assert fresh["target"] in [row["new_anchor"] for row in csv.DictReader(stream)]
    print("changed pronunciation automatically reused:",target["action"]=="REUSE")
    if "--strict" in sys.argv:
        assert frag in ids and target["action"]!="REUSE"
