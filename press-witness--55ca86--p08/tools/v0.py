"""Compare explicit keys to Poppler's effective boxes on an actual intake."""
from pathlib import Path
import subprocess
import pikepdf

path = Path(__file__).resolve().parents[1] / 'samples/openprinting/a4-portrait-vector-color.pdf'
with pikepdf.open(path, inherit_page_attributes=False) as doc:
    page = doc.pages[0].obj
    print("page object:", page.objgen, "explicit keys:", sorted(page.keys()), flush=True)
subprocess.run(['pdfinfo', '-box', str(path)], check=True)
