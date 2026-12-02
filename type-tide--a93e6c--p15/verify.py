"""Independent per-frame decode, contact-strip cut inspection, and extraction parity."""
import json
import math
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from make import FILM, ROOT, decode, font, probe

# Explicit editor's export specification, independent of score.json and render().
FPS=24
TOTAL=648
SEAMS=[120,240,372,504]
READ=[66,186,330,450,588]

def main():
    meta=probe(FILM)
    assert meta=={"codec":"h264","pixel_format":"yuv420p","size":[960,540],
        "fps":"24/1","decoded_frames":TOTAL,"duration":27.0,"audio_streams":0},meta
    offsets=[-17,-9,-3,-1,0,3,8]
    target={s+q for s in SEAMS for q in offsets}|set(READ)
    thumbs={}
    mad={}
    args=["ffmpeg","-v","error","-threads","1","-i",str(FILM),"-vf","scale=240:135",
          "-f","rawvideo","-threads","1","-pix_fmt","rgb24","-"]
    count=0;previous=None
    with subprocess.Popen(args,stdout=subprocess.PIPE) as proc:
        while True:
            data=proc.stdout.read(240*135*3)
            if not data:
                break
            assert len(data)==240*135*3
            rgb=np.frombuffer(data,dtype="uint8").reshape(135,240,3)
            if count in target:
                thumbs[count]=Image.fromarray(rgb.copy())
            if previous is not None:
                mad[count]=float(np.abs(rgb.astype(float)-previous).mean())
            previous=rgb.astype(float)
            count+=1
        assert proc.wait()==0
    assert count==TOTAL
    sheet=Image.new("RGB",(7*161+15,4*113+35),"#ece1c6")
    d=ImageDraw.Draw(sheet)
    d.text((9,6),"JOIN PROOFS     /     continuous decode     /     frame numbers",font=font(14),fill="#183138",anchor="lt")
    for i,s in enumerate(SEAMS):
        for j,q in enumerate(offsets):
            n=s+q;x=8+j*161;y=30+i*113
            sheet.paste(thumbs[n].resize((156,88),Image.Resampling.LANCZOS),(x,y))
            d.text((x,y+89),str(n),font=font(13),fill="#183138",anchor="lt")
    sheet.save(ROOT/"evidence/v3/joins.jpg",quality=90,subsampling=0)
    delta={str(f):round(mad[f],3) for f in SEAMS}
    # In a range of 0–255, no terminal cut should produce more than 4 levels of
    # mean change after the moving wipe has reached the top of the image.
    assert max(delta.values())<4,delta
    # Compare fast-seek poster pixels to direct full-stream frame selection. Include
    # two off-grid times since "current picture" must round down, never forward.
    matches=[]
    with tempfile.TemporaryDirectory() as temp:
        for t in [0.02,7.75,13.78,26.99]:
            n=math.floor(t*FPS)
            targetfile=Path(temp)/"select.png"
            subprocess.run(["ffmpeg","-v","error","-y","-threads","1","-i",str(FILM),
                "-vf",f"select=eq(n\\,{n})","-frames:v","1","-threads","1",str(targetfile)],check=True)
            assert np.array_equal(decode(FILM,t),Image.open(targetfile)),(t,n)
            matches.append([t,n])
    print(json.dumps({"frames_read":count,"join_mean_RGB_difference":delta,
        "poster_matches_independent_frame_selection":matches},indent=2))
if __name__=="__main__":
    main()
