"""Trace an actual sign post at the station railing, commit its move, then reverse it."""
import json
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image, ImageDraw

from demo import font
from depth_seams import write_json
from make_plate import backing
from verify import command


def build():
    source=Path("examples/inserted")
    xy=(149,86)
    with tempfile.TemporaryDirectory() as temp:
        near=Path(temp)/"near"
        back=Path(temp)/"restored"
        proposed=json.loads(command("probe",source,*xy,"--move","exit",-4,"--json").stdout)
        command("edit",source,"--move","exit",-4,"--at",*xy,"-o",near)
        command("edit",near,"--move","exit",4,"--at",*xy,"-o",back)
        trace=json.loads((near/"trace.json").read_text())
        assert proposed["before"]==trace["before_edit"]
        assert all(trace[k]==v for k,v in proposed["after"].items())
        assert proposed["after"]["linear_premultiplied_rgba"]==np.load(near/"linear.npy")[86,149].tolist()
        original=np.load(source/"linear.npy")
        restored=np.load(back/"linear.npy")
        assert np.array_equal(original,restored)
        assert np.array_equal(Image.open(source/"flat.png"),Image.open(back/"flat.png"))
        probe=json.loads(command("probe",back,*xy,"--json").stdout)
        assert probe["before"]==proposed["before"]
        write_json(Path("evidence/station-edit.json"),dict(pixel=xy,forward=proposed,
                   restored_max_abs_error=float(np.max(abs(restored-original))),
                   identical_png_pixels=int(np.prod(original.shape[:2]))))
        board=Image.new("RGB",(1020,644),"#111A20")
        d=ImageDraw.Draw(board)
        def text(x,y,value,size,color="#EDF2E9",bold=False,mono=False):
            d.text((x,y),value,font=font(size,bold,mono),fill=color,anchor="lt")
        text(33,25,"STATION 04  /  SOURCE REPLAY",15,"#92DAD5",True,True)
        text(32,59,"Across the railing",46,bold=True)
        text(32,126,"Pixel (149, 86)  /  holdout at Z 3.0",18,"#A4B4B7",mono=True)
        for x,folder,label,state in ((34,source,"01   Behind the cut",proposed["before"]),
                                     (522,near,"02   Moved in front",proposed["after"])):
            text(x,180,label,24,bold=True)
            pic=backing(Image.open(folder/"flat.png"))
            # Actual source pixel edges, magnified 10x. Outline the probed texel.
            x0,y0,scale=129,74,10
            pic=pic.crop((x0,y0,x0+45,y0+23)).resize((450,230),Image.Resampling.NEAREST)
            board.paste(pic,(x,226))
            cx=x+(xy[0]-x0)*scale
            cy=226+(xy[1]-y0)*scale
            d.rectangle((cx-1,cy-1,cx+scale,cy+scale),outline="#FFD199",width=2)
            sign=next(c for c in state["candidates"] if c["ids"]==["exit"])
            text(x,484,f"Sign Z {sign['z']:.1f}  /  {sign['holdout_test'].upper()}",19,"#FFAE79",True,True)
            rgba=state["linear_premultiplied_rgba"]
            text(x,528,"RGBA  "+"  ".join(f"{v:.3f}" for v in rgba),16,mono=True)
        d.line((34,578,971,578),fill="#425158")
        text(34,600,"Reverse edit restored all 28,672 RGBA pixels.",18,"#92DAD5",mono=True)
        board.save("evidence/fence-crossing.png")


if __name__=="__main__":
    build()
