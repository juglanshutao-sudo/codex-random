"""Render the film, extract an encoded poster, make a contact sheet, or inspect the film."""
import argparse
import io
import json
from pathlib import Path
import subprocess
import tempfile
from PIL import Image, ImageDraw
from artwork import ROOT, W, H, FPS, SCORE, SHOTS, STARTS, font, render

FILM = ROOT / "film/salt-in-the-teeth.mp4"
SHEET = ROOT / "film/contact.jpg"

def encode(output):
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staged=Path(temp)/"edition.mp4"
        args=["ffmpeg","-v","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size",
              f"{W}x{H}","-framerate",str(FPS),"-i","-","-an","-c:v","libx264","-threads","1",
              "-preset","fast","-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",
              "-metadata","title="+SCORE["english_title"],str(staged)]
        with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
            for frame in range(round(STARTS[-1]*FPS)):
                proc.stdin.write(render(frame/FPS).tobytes())
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("encoder failed")
        staged.replace(output)

def probe(path):
    meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_streams",
        "-show_format","-of","json",str(path)]))
    s=meta["streams"]
    if len(s)!=1 or s[0]["codec_type"]!="video":
        raise ValueError("expected one video stream and silence")
    v=s[0]
    return {"codec":v["codec_name"],"pixel_format":v["pix_fmt"],"size":[v["width"],v["height"]],
        "fps":v["r_frame_rate"],"decoded_frames":int(v["nb_read_frames"]),
        "duration":float(meta["format"]["duration"]),"audio_streams":0}

def decode(path, sec):
    if not 0<=sec<STARTS[-1]:
        raise ValueError(f"time must be in [0, {STARTS[-1]:g})")
    # Index by frame, even at off-grid times. Extract the picture displayed at time sec.
    n=int(sec*FPS)
    png=subprocess.check_output(["ffmpeg","-v","error","-threads","1","-ss",f"{n/FPS:.8f}",
        "-i",str(path),"-map","0:v:0","-frames:v","1","-threads","1","-c:v","png","-f","image2pipe","-"])
    return Image.open(io.BytesIO(png)).convert("RGB")

def contact(path, dest):
    thumb=(320,180);gap=8
    sheet=Image.new("RGB",(1000,1120),"#ece1c6")
    d=ImageDraw.Draw(sheet)
    d.text((15,13),"齿间盐  /  Salt in the Teeth",font=font(24),fill="#183138",anchor="lt")
    d.text((15,49),"CONTACT PRINT     /     24 fps",font=font(13),fill="#435958",anchor="lt")
    for i,s in enumerate(SHOTS):
        for j,offset in enumerate([.5,s["hold"],s["duration"]-.375]):
            sec=STARTS[i]+offset
            still=decode(path,sec).resize(thumb, Image.Resampling.LANCZOS)
            x=12+j*(thumb[0]+gap)
            y=79+i*207
            sheet.paste(still,(x,y))
            d.text((x,y+184),f"{s['id'].upper()}   /   {sec:05.2f} s",font=font(13),fill="#183138",anchor="lt")
    sheet.save(dest,quality=88,subsampling=0)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    cmd=p.add_subparsers(dest="action",required=True)
    for action in ("all","render","contact","check","poster"):
        sp=cmd.add_parser(action)
        sp.add_argument("--film",type=Path,default=FILM)
        if action=="poster":
            sp.add_argument("seconds",type=float)
            sp.add_argument("output",type=Path)
        if action=="contact":
            sp.add_argument("--output",type=Path,default=SHEET)
    a=p.parse_args()
    if a.action in ("all","render"):
        encode(a.film)
    if a.action in ("all","check"):
        report=probe(a.film)
        expected={"codec":"h264","pixel_format":"yuv420p","size":[W,H],"fps":f"{FPS}/1",
            "decoded_frames":round(FPS*STARTS[-1]),"duration":STARTS[-1],"audio_streams":0}
        if report!=expected:
            raise SystemExit(f"Stream mismatch: {report} != {expected}")
        print(json.dumps(report,ensure_ascii=False,indent=2))
    if a.action in ("all","contact"):
        contact(a.film,SHEET if a.action=="all" else a.output)
    if a.action=="poster":
        decode(a.film,a.seconds).save(a.output)

if __name__=="__main__":
    main()
