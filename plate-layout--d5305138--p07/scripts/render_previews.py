"""Render every PDF page with Poppler; create review contact sheets, not screenshots."""
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/"evidence"
if not shutil.which("pdftoppm") or not shutil.which("pdfinfo"):
    raise SystemExit("Install Poppler (pdftoppm and pdfinfo) to reproduce visual previews.")
manifest=[]
for case in ["96","384","custom","empty","unicode"]:
    pdf=ROOT/f"examples/output-{case}/plate-atlas.pdf"
    info=subprocess.check_output(["pdfinfo",str(pdf)],text=True)
    pages=int(re.search(r"^Pages:\s+(\d+)",info,re.M).group(1))
    render_dir=ROOT/f"tmp/render-{case}"; render_dir.mkdir(parents=True,exist_ok=True)
    subprocess.run(["pdftoppm","-png","-scale-to","1190",str(pdf),str(render_dir/"page")],check=True)
    images=sorted(render_dir.glob("page-*.png"),key=lambda p:int(p.stem.split("-")[-1]))[:pages]
    if len(images)!=pages: raise RuntimeError("Page render count mismatch")
    shutil.copyfile(images[0],EVIDENCE/f"preview-{case}.png")
    if case=="384": shutil.copyfile(images[1],EVIDENCE/"preview-384-detail.png")
    contacts=[]
    for batch in range(math.ceil(pages/8)):
        subset=images[batch*8:(batch+1)*8]
        sheet=Image.new("RGB",(1230,math.ceil(len(subset)/2)*451),"#e4ebed"); draw=ImageDraw.Draw(sheet)
        for i,path in enumerate(subset):
            with Image.open(path) as im:
                thumb=im.convert("RGB"); thumb.thumbnail((595,421),Image.Resampling.LANCZOS)
                x,y=(i%2)*615+10,(i//2)*451+20
                sheet.paste(thumb,(x,y)); draw.text((x,y-15),f"{case} / page {batch*8+i+1}",fill="#192e37")
        name=f"preview-{case}-contact-{batch+1}.png"; sheet.save(EVIDENCE/name); contacts.append(f"evidence/{name}")
    manifest.append({"case":case,"pdf":str(pdf.relative_to(ROOT)),"pages":pages,"all_pages_rendered":len(images),"contacts":contacts,"image_type":"Poppler PDF render; not browser screenshot"})
    print(f"{case}: {pages} PDF pages rendered; {len(contacts)} contact sheet(s)",flush=True)
(EVIDENCE/"render-manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
