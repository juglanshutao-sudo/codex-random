"""V0 comparison: straight erosion on the left, a preserved moving stroke on the right."""
import argparse
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parent
FONT = ROOT / "assets/SaltStudySerif.otf"
F = ImageFont.truetype(str(FONT), 120)
SM = ImageFont.truetype(str(FONT), 14)

def frame(k, same_ink=False):
    im = Image.new("RGB", (480, 270), "#efe5cb")
    d = ImageDraw.Draw(im)
    p = min(1.0, max(0.0, (k - 9) / 40))
    for x, label in [(42, "ERASE"), (282, "CARRY")]:
        tile = Image.new("L", (140, 135))
        ImageDraw.Draw(tile).text((0, 0), "门", font=F, anchor="lt", fill=255)
        # The leading dot occupies this isolated box at this size.
        dot = tile.crop((20, 0, 46, 24))
        if label == "CARRY":
            ImageDraw.Draw(tile).rectangle((20, 0, 45, 23), fill=0)
        ImageDraw.Draw(tile).rectangle((0, 0, 140, round(135*p)-1), fill=0) if p > .015 else None
        im.paste("#213a45", (x, 48), tile)
        if label == "CARRY":
            im.paste("#213a45" if same_ink else "#aa4933", (x+20+round(50*p), 48+round(100*p)), dot)
        d.text((x, 215), label, font=SM, fill="#213a45")
    return im

if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--same-ink", action="store_true", help="run the V2 color-controlled trial")
    opts = args.parse_args()
    out = ROOT / ("evidence/v2/same-ink-trial.mp4" if opts.same_ink else "evidence/v0-comparison.mp4")
    proc = subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pixel_format",
        "rgb24","-video_size","480x270","-framerate","18","-i","-","-an","-c:v","libx264",
        "-threads","2","-pix_fmt","yuv420p","-movflags","+faststart", str(out)], stdin=subprocess.PIPE)
    for k in range(63):
        proc.stdin.write(frame(k, same_ink=opts.same_ink).tobytes())
    proc.stdin.close()
    if proc.wait():
        raise SystemExit("V0 encode failed")
