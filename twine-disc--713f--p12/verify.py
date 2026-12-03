"""Read back film and print plates with independent decoders and check the model."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import tempfile

import fitz
import numpy as np
from PIL import Image, ImageDraw

import atelier

MM = 25.4 / 72


def check_model():
    size = 51
    red = Image.new("RGBA", (size, size), (255, 0, 0, 255))
    blue = Image.new("RGBA", (size, size), (0, 0, 255, 255))
    pair = red, blue
    def middle(im):
        return im.getpixel((25, 25))
    assert middle(atelier.project(pair, 0, "white")) == (255, 0, 0)
    assert middle(atelier.project(pair, math.pi, "white")) == (0, 0, 255)
    edge = np.asarray(atelier.project(pair, math.pi/2, "white"))
    assert np.any(edge != 255, axis=(1,2)).sum() == 1
    # The centre ray sees no background. A full opening integrates half of each
    # primary in linear light, whose sRGB encoding is 188 after rounding.
    full = [middle(atelier.exposure(pair, p, 8, 125, 64, "white")) for p in (.2, 2.4, 5.2)]
    assert all(p == (188,0,188) for p in full)
    assert middle(atelier.exposure(pair, 0, 8, 0, 8, "white")) == (255,0,0)
    # A single off-axis mark must preserve right/above when the reverse fully faces us.
    marked = Image.new("RGBA", (size,size))
    ImageDraw.Draw(marked).point((39,11), fill="black")
    half = atelier.project((red,marked), math.pi, "white")
    assert half.getpixel((39,11)) == (0,0,0)
    return {"front": [255,0,0], "back": [0,0,255], "edge_rows": 1,
            "full_turn_srgb": full, "registered_marker":[39,11]}


def vector_size(drawings, width, height):
    return [g["rect"] for g in drawings if abs(g["rect"].width*MM-width)<.015
            and abs(g["rect"].height*MM-height)<.015]


def check_print(out):
    doc = fitz.open(out/"tide-post-A4.pdf")
    assert len(doc)==3
    checked = []
    for p in doc:
        assert abs(p.rect.width*MM-297)<.02 and abs(p.rect.height*MM-210)<.02
        drawings = p.get_drawings()
        cuts = vector_size(drawings,94,94)
        holes = sorted(vector_size(drawings,2.5,2.5), key=lambda r:r.x0)
        ruler = vector_size(drawings,50,3)
        assert len(cuts)==2 and len(holes)==4 and len(ruler)==1
        centres = [[round((r.x0+r.x1)*.5*MM,3), round((r.y0+r.y1)*.5*MM,3)] for r in holes]
        assert centres == [[37.,92.],[119.,92.],[178.,92.],[260.,92.]]
        checked.append({"page":p.number+1,"cut_diameters_mm":[94,94],
                        "hole_centres_mm":centres, "ruler_mm":50})
    return checked


def decode(out, t, tmp):
    img = tmp/f"{t}.png"
    subprocess.run(["ffmpeg","-loglevel","error","-y","-ss",str(t),"-i",
                    str(out/"tide-post.mp4"),"-frames:v","1",str(img)],check=True)
    with Image.open(img) as im:
        return im.convert("RGB")


def check_film(out, evidence):
    info = json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames",
        "-show_entries","stream=codec_name,width,height,nb_read_frames,duration,avg_frame_rate",
        "-of","json",str(out/"tide-post.mp4")]))["streams"][0]
    assert info["nb_read_frames"]=="360" and info["codec_name"]=="h264"
    assert float(info["duration"])==15 and info["avg_frame_rate"]=="24/1"
    all_panels = []
    deltas = []
    with tempfile.TemporaryDirectory() as tmp:
        for start in (0,5,10):
            frames = [decode(out,start+offset,Path(tmp)) for offset in (0,.5,1,1.5)]
            panels = [np.asarray(f.crop((390,158,610,378)),np.int16) for f in frames]
            delta = [round(float(np.abs(panels[k]-panels[0]).mean()),3) for k in (1,2)]
            assert min(delta) > .6
            deltas.append(delta)
            all_panels.extend([f.resize((414,240), Image.Resampling.LANCZOS) for f in frames])
    contact = Image.new("RGB",(414*4,240*3))
    for i,panel in enumerate(all_panels):
        contact.paste(panel, (i%4*414,i//4*240))
    contact.save(evidence/"film-contact.jpg",quality=90)
    return {"stream":info, "instant_crop_phase_90_and_180_mean_code_difference":deltas}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=atelier.ROOT/"output")
    p.add_argument("--evidence",type=Path,default=atelier.ROOT/"evidence")
    a=p.parse_args()
    a.evidence.mkdir(exist_ok=True,parents=True)
    report={"optics":check_model(),"pdf":check_print(a.out),"film":check_film(a.out,a.evidence)}
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    main()
