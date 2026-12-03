"""Two-door duplex experiment. Units are millimetres measured from top left."""
import json
from pathlib import Path

import fitz
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
MM = 72 / 25.4
W, H, HINGE = 210, 297, 223
TOP = 2 * HINGE - H
SITES = (("PIER", "COVE"), ("BRIDGE", "FERRY"))


def run():
    doc = fitz.open()
    for side in ("front", "back"):
        page = doc.new_page(width=W*MM, height=H*MM)
        for i, pair in enumerate(SITES):
            x, y = 105*i + 15, TOP+33
            text = pair[side == "front"]
            if side == "back":
                x, y = W-x, 2*HINGE-y
            page.insert_text((x*MM,y*MM), text, fontsize=24,
                             rotate=180 if side=="back" else 0)
        if side == "front":
            page.draw_line((105*MM,HINGE*MM),(105*MM,H*MM))
            page.draw_line((0,HINGE*MM),(W*MM,HINGE*MM),dashes="[3 2]")
    doc.save(OUT/"two-doors.pdf")
    # Reopen the emitted document; apply the physical flip and hinge to its pixels.
    doc.close()
    with fitz.open(OUT/"two-doors.pdf") as printed:
        def raster(page):
            pix=page.get_pixmap(matrix=fitz.Matrix(2/MM,2/MM))
            return Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
        base, verso = [raster(page) for page in printed]
        atlas = Image.new("RGB",(420,4*175),"#ece9dc")
        records=[]
        for n in range(4):
            open_bits=f"{n:02b}"
            result=base.crop((0,TOP*2,420,HINGE*2))
            words=[]
            for i, bit in enumerate(open_bits):
                x=105*i
                if bit=="0":
                    region=verso.crop(((W-x-105)*2,HINGE*2,(W-x)*2,H*2))
                    result.paste(region.rotate(180),(x*2,0))
                words.append(SITES[i][int(bit)])
                block=result.crop((x*2+18,43,x*2+190,76)).convert("L")
                assert sum(v < 145 for v in block.getdata()) > 70
            atlas.paste(result,(0,n*175+20))
            ImageDraw.Draw(atlas).text((4,n*175+3),open_bits+"  "+" / ".join(words),fill="black")
            records.append({"state":open_bits,"expect":words})
        atlas.save(OUT/"four-states.png")
    (OUT/"raw.json").write_text(json.dumps({"hinge_mm":HINGE,"top_mm":TOP,"raster_px_per_mm":2,"states":records},indent=2)+"\n")


if __name__=="__main__":
    run()
