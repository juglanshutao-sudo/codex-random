"""Inspect the package declarations without using the finished resolver."""
from pathlib import Path
import subprocess
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from make_examples import NS

root = Path(__file__).resolve().parents[1]
path = root / "examples" / "field-before.odt"
with ZipFile(path) as archive:
    assert archive.infolist()[0].filename == "mimetype"
    declarations = []
    for member in ("styles.xml", "content.xml"):
        for node in ET.fromstring(archive.read(member)).iter():
            for child in node:
                indent = child.get(f"{{{NS}xsl-fo-compatible:1.0}}margin-left")
                if indent is not None:
                    name = node.get(f"{{{NS}style:1.0}}name", "(default)")
                    declarations.append((member, name, indent))
    for observation in declarations:
        print(*observation, sep=" | ")
    assert [x[1:] for x in declarations] == [
        ("(default)", "0cm"), ("Body", "0.3cm"), ("Field", "0.8cm"), ("P1", "0.8cm")]
for path in sorted((root / "examples").glob("field-*.odt")):
    reopened = subprocess.check_output(["pandoc", str(path), "-t", "plain"], text=True)
    assert "东堤刻度线 在退潮后露出。" in reopened
    print(f"Pandoc reopened {path.name}: {reopened.strip()}")
