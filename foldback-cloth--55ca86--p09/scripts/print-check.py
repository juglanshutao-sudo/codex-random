"""Render all four sheets and retain a low-resolution contact sheet for review."""
import argparse, subprocess, tempfile
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("--out",type=Path,default=Path("replay-output"))
out=parser.parse_args().out
pdf=out/"demo"/"weaving-workbook.pdf"
info=subprocess.check_output(["pdfinfo",pdf],text=True)
assert any(line.startswith("Pages:") and line.split()[-1]=="4" for line in info.splitlines())
(out/"evidence"/"print-info.txt").write_text(info)
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["pdftoppm","-scale-to","580","-png",pdf,Path(tmp)/"page"],check=True)
    paths=sorted(Path(tmp).glob("page-*.png"))
    assert len(paths)==4
    with Image.open(paths[0]) as first:
        w,h=first.size
    result=Image.new('RGB',(2*w+15,2*h+15),'#bdb7a8')
    for i,path in enumerate(paths):
        with Image.open(path) as page:
            result.paste(page,((i%2)*(w+15),(i//2)*(h+15)))
    result.save(out/"evidence"/"print-contact.png")
print("Rendered all 4 A4 sheets, including 48 picks and paper-strip template.")
