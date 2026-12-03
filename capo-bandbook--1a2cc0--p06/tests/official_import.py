"""Extract the public example from a locally downloaded ChordPro tutorial page."""
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


class CodeBlocks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.open = False
        self.blocks = []

    def handle_starttag(self, tag, attrs):
        if tag == "pre":
            self.open = True
            self.blocks.append("")

    def handle_endtag(self, tag):
        if tag == "pre":
            self.open = False

    def handle_data(self, data):
        if self.open:
            self.blocks[-1] += data


doc = CodeBlocks()
doc.feed(Path(sys.argv[1]).read_text())
source = next(block for block in doc.blocks if "# A simple ChordPro song." in block)
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp)
    (path/"official.cho").write_text(source)
    subprocess.run([sys.executable, "-B", str(ROOT/"bandbook.py"), str(path/"official.cho"), str(path/"parts"),
                    "--source-key", "D", "--key", "F", "--capo", "3"], check=True, stdout=subprocess.DEVNULL)
    for part, key in (("concert","F"),("guitar","D")):
        exported = (path/"parts"/(part+".cho")).read_text()
        assert "{key: "+key+"}" in exported
        assert "{start_of_chorus}" in exported and "{comment: Chorus}" in exported
    print("PASS official introductory ChordPro example; supplied missing written key D")
    print(f"{len(source.splitlines())} lines; UTF-8 SHA256 {hashlib.sha256(source.encode()).hexdigest()}")
    print("Generated concert F; guitar D, capo 3; preserved chorus and comment")
