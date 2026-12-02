"""Render a complete edition into a directory using an atomic movie replacement."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw
from carbon import DURATION, MOVEMENTS, RATE, STILLS, Sheet
from sound import write_track


def run(*args, **kwargs):
    return subprocess.run(list(map(str,args)),check=True,**kwargs)


def ffmpeg(*args,**kwargs):
    return run("ffmpeg","-hide_banner","-loglevel","error","-threads","1","-filter_threads","1","-y",*args,**kwargs)


def decode_still(movie,index):
    data=ffmpeg("-i",movie,"-vf",f"select=eq(n\\,{index})","-frames:v","1","-f","image2pipe",
        "-vcodec","png","-threads","1","pipe:1",stdout=subprocess.PIPE).stdout
    from io import BytesIO
    return Image.open(BytesIO(data)).convert("RGB")


def render(folder, seed, width, fps):
    folder.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(prefix=".render-",dir=folder) as tmp:
        work=Path(tmp)
        m=work/"carbon-chorus.mp4"
        track=work/"original.wav"
        write_track(track,seed)
        sheet=Sheet(seed,width)
        cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-threads","1","-filter_threads","1",
             "-f","rawvideo","-pix_fmt","rgb24","-s",f"{width}x{sheet.height}","-r",str(fps),"-i","pipe:0",
             "-i",str(track),"-c:v","libx264","-threads","1","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",
             "-c:a","aac","-b:a","96k","-movflags","+faststart","-metadata","title=Carbon Chorus",str(m)]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        sampling={round(t*fps):name for t,name in STILLS}
        hashes={}
        try:
            for index in range(fps*DURATION):
                sheet.advance(index*(RATE//fps))
                raw=sheet.image().tobytes()
                if index in sampling:
                    hashes[sampling[index]]=hashlib.sha256(raw).hexdigest()
                p.stdin.write(raw)
        finally:
            p.stdin.close()
            result=p.wait()
        if result:
            raise RuntimeError(f"FFmpeg encoder exited with status {result}")
        clips=work/"stills"
        clips.mkdir()
        poster=Image.new("RGB",(720,3*226),(237,229,207))
        label=ImageDraw.Draw(poster)
        stats={}
        for j,(index,name) in enumerate(sampling.items()):
            frame=decode_still(m,index)
            frame.save(clips/f"{name}.png",optimize=True)
            rgb=np.asarray(frame,dtype=float)
            grey=rgb.mean(axis=2)
            stats[name]={"frame":index,"seconds":index/fps,"raw_sha256":hashes[name],
                "decoded_sha256":hashlib.sha256(frame.tobytes()).hexdigest(),
                "fraction_below_180":round(float(np.mean(grey<180)),6),
                "fraction_below_210":round(float(np.mean(grey<210)),6)}
            thumbnail=frame.resize((360,202),Image.Resampling.LANCZOS)
            left=(j%2)*360
            top=(j//2)*226
            poster.paste(thumbnail,(left,top))
            label.text((left+14,top+204),f"{index/fps:05.2f} s   {name.upper()}",fill=(70,62,50))
        label.text((385,512),"CARBON CHORUS",fill=(65,50,37))
        label.text((385,537),f"Edition {seed}  /  22 seconds",fill=(88,75,60))
        poster.save(work/"contact.jpg",quality=92)
        data={"version":"3.0","seed":seed,"width":width,"height":sheet.height,"fps":fps,"frames":fps*DURATION,
              "duration_seconds":DURATION,"audio":"Original mono score, 24 kHz",
              "score":[{"start":a,"end":b,"movement":s} for a,b,s in MOVEMENTS],
              "stills":stats,"movie_sha256":hashlib.sha256(m.read_bytes()).hexdigest()}
        (work/"edition.json").write_text(json.dumps(data,indent=2)+"\n")
        (folder/"stills").mkdir(exist_ok=True)
        for s in clips.iterdir():
            os.replace(s,folder/"stills"/s.name)
        for artifact in ("contact.jpg","original.wav","carbon-chorus.mp4","edition.json"):
            os.replace(work/artifact,folder/artifact)
        print(f"Edition {seed} | {width}x{sheet.height} | {fps*DURATION} frames | {folder/'carbon-chorus.mp4'}")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",type=int,default=619)
    p.add_argument("--width",type=int,default=768,help="16:9 width in multiples of 32, 160–1920")
    p.add_argument("--fps",type=int,choices=(8,12,24),default=24)
    p.add_argument("--out",type=Path,default=Path("edition"))
    a=p.parse_args()
    if not 160<=a.width<=1920 or a.width%32: p.error("width must be 160–1920 and divisible by 32")
    if not 0<=a.seed<2**32: p.error("seed must be an unsigned 32-bit integer")
    render(a.out,a.seed,a.width,a.fps)
if __name__=="__main__":
    main()
