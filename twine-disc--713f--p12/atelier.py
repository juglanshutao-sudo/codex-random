"""Make the Tide Post paper plates and a time-resolved optical print film."""
import argparse
import json
import math
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
SCENES = json.loads((ROOT / "scenes.json").read_text())
PAPER = "#fff8df"
DARK = "#173d46"
TEAL = "#65968d"
RED = "#b6482f"
PALE = "#f4efde"
GOLD = "#e6a86a"
MM = "Noto Sans CJK SC, sans-serif"
SERIF = "Noto Serif CJK SC, serif"
ET.register_namespace("", "http://www.w3.org/2000/svg")


def artwork(scene, side, art_dir):
    path = art_dir / f"{scene['id']}-{side}.svg"
    doc = ET.parse(path).getroot()
    if doc.get("viewBox") != "0 0 320 320":
        raise ValueError(f"{path}: artwork requires viewBox 0 0 320 320")
    return "".join(ET.tostring(child, encoding="unicode") for child in doc)


def txt(x, y, value, size=3, color=DARK, font=MM, anchor="start", bold=False):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{700 if bold else 400}" font-family="{font}" text-anchor="{anchor}">'
            f'{escape(value)}</text>')


def sheet(scene, art_dir):
    c = [f'<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210">',
         '<rect width="297" height="210" fill="white"/>',
         txt(12, 12, "T H E   T I D E   P O S T", 3.3, RED, bold=True),
         txt(12, 26, "潮汐来信", 10, font=SERIF, bold=True),
         txt(68, 25, "线轴幻盘  /  纸上三幕", 4),
         txt(285, 16, scene["time"]+"   /   "+scene["english"].upper(), 4, anchor="end"),
         txt(285, 25, "第 "+scene["id"]+" 幕   "+scene["name"], 5.3, font=SERIF, anchor="end", bold=True),
         '<path d="M12 31H285" stroke="#173d46" stroke-width=".42"/>']
    for side, cx, suffix, part in zip("ab", (78, 219), ("A", "B"), scene["parts"]):
        drawing = artwork(scene, side, art_dir)
        c.extend([txt(cx, 40, f"{suffix} 面   /   {part}", 3.7, anchor="middle", bold=True),
                  f'<circle cx="{cx}" cy="92" r="47" fill="{PAPER}" stroke="{DARK}" stroke-width=".28"/>',
                  f'<g transform="translate({cx-47} 45) scale({94/320})">{drawing}</g>'])
        for sign in (-1, 1):
            x = cx + sign*41
            c.append(f'<circle cx="{x}" cy="92" r="1.25" stroke="{DARK}" fill="white" stroke-width=".3"/>')
            for dot in range(1 if sign == -1 else 2):
                c.append(f'<circle cx="{x-sign*(3.2+dot*1.05)}" cy="92" r=".32" fill="{RED}"/>')
        c.extend([txt(cx-41, 145, "单点", 2.65, anchor="middle"),
                  txt(cx+41, 145, "双点", 2.65, anchor="middle"),
                  txt(cx, 145, "横轴   ·   两孔中心距 82 mm", 3, anchor="middle")])
    c.extend(['<path d="M12 151H285" stroke="#173d46" stroke-width=".35"/>',
              txt(12, 161, scene["line"], 5.1, font=SERIF, bold=True)])
    steps = [
        (12,"01   剪圆","按实际大小单面打印。沿两条外圈剪下，","另剪一直径 94 mm 的薄卡作夹芯。"),
        (108,"02   对孔粘合","A 面朝上，沿两孔横轴翻成朝下，放平。","上放夹芯及朝上的 B。单点对单点，粘牢。"),
        (205,"03   拈绳看合像","胶干后沿孔心穿透三层。两侧各系绳环。","两手拉平绳环，拈绳蓄转，再轻拉。")]
    for x,title,one,two in steps:
        c.extend([txt(x,171,title,3.7,RED,bold=True), txt(x,178,one,3.5),txt(x,184,two,3.5)])
    c.extend(['<path d="M12 193H285" stroke="#173d46" stroke-width=".22"/>',
              '<path d="M12 201v-3m0 1.5h50m0 -1.5v3" stroke="#173d46" fill="none" stroke-width=".4"/>',
              txt(66, 201, "校验尺  50 mm", 2.9), txt(285,201,"A4 横向  •  100%  /  "+scene["id"]+"  OF  03",3.1,anchor="end"), '</svg>'])
    return "\n".join(c)


def run(args):
    subprocess.run([str(item) for item in args], check=True, stdout=subprocess.DEVNULL)


def make_print(out, tmp, art_dir):
    pages = []
    for scene in SCENES:
        svg = out / f"plate-{scene['id']}.svg"
        svg.write_text(sheet(scene, art_dir))
        pdf = tmp / f"{scene['id']}.pdf"
        run(["inkscape", svg, "--export-text-to-path", f"--export-filename={pdf}"])
        pages.append(pdf)
    run(["pdfunite", *pages, out / "tide-post-A4.pdf"])


def raster(source, target, size):
    run(["inkscape", source, f"--export-width={size}", f"--export-height={size}",
         f"--export-filename={target}"])
    with Image.open(target) as im:
        return im.convert("RGBA")


def disc(art, size):
    image = Image.new("RGBA", (size, size))
    draw = ImageDraw.Draw(image)
    draw.ellipse((1, 1, size-2, size-2), fill=PAPER, outline="#e1d8b9", width=2)
    image.alpha_composite(art.resize((size, size), Image.Resampling.LANCZOS))
    return image


def project(faces, phase, bg):
    """The back texture is defined in its own half-turn viewing frame."""
    k = math.cos(phase)
    size = faces[0].width
    height = max(1, round(size * abs(k)))
    plane = faces[0 if k >= 0 else 1].resize((size, height), Image.Resampling.BILINEAR)
    frame = Image.new("RGB", (size, size), bg)
    frame.paste(plane, (0, (size-height)//2), plane)
    return frame


def to_linear(v):
    return np.where(v <= .04045, v/12.92, ((v+.055)/1.055)**2.4)


LUT = to_linear(np.arange(256, dtype=np.float32)/255)


def exposure(faces, phase, rotation_hz, milliseconds, samples, bg):
    width = math.tau * rotation_hz * milliseconds / 1000
    if width == 0:
        return project(faces, phase, bg)
    sums = np.zeros((faces[0].height, faces[0].width, 3), np.float32)
    for i in range(samples):
        p = phase + width*((i+.5)/samples - .5)
        sums += LUT[np.asarray(project(faces, p, bg))]
    avg = sums/samples
    enc = np.where(avg <= .0031308, 12.92*avg, 1.055*avg**(1/2.4)-.055)
    return Image.fromarray(np.round(enc.clip(0,1)*255).astype("uint8"))


@lru_cache(maxsize=24)
def font(size, kind="sans"):
    fonts = {
        "sans": "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "bold": "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "serif": "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
        "italic": "/usr/share/fonts/opentype/urw-base35/URWBookman-LightItalic.otf"}
    return ImageFont.truetype(fonts[kind], size, index=2 if kind != "italic" else 0)


def label(draw, x, y, value, size, color, kind="sans"):
    draw.text((x,y), value, fill=color, font=font(size,kind), anchor="lt")


def film_base(scene, layers, rotation_hz, ms):
    # The hero is a registration proof. Both optical windows are independently rendered.
    frame = Image.new("RGB", (1104,640), PALE)
    d = ImageDraw.Draw(frame)
    d.rectangle((0,0,595,640), fill=DARK)
    label(d,34,31,"THE TIDE POST",20,GOLD,"italic")
    label(d,34,64,"潮汐来信",42,PAPER,"serif")
    label(d,433,48,scene["time"]+"   潮时",15,PAPER)
    d.line((34,124,559,124), fill=TEAL,width=1)
    art = layers[0].copy()
    art.alpha_composite(layers[1])
    plate = disc(art,316)
    d.line((46,307,550,307),fill=GOLD,width=2)
    for x in (57,529):
        d.ellipse((x-9,303,x+9,311),outline=GOLD,width=1)
    frame.paste(plate,(140,149),plate)
    label(d,36,490,scene["id"],24,GOLD,"italic")
    label(d,94,478,scene["name"],42,PAPER,"serif")
    label(d,205,495,scene["english"],21,GOLD,"italic")
    label(d,36,552,scene["line"],20,PAPER)
    label(d,36,604,"套合绘稿   /   两面图案对位示意",14,"#b5cbbf")
    label(d,622,35,"旋转观察",29,DARK,"serif")
    label(d,622,80,f"{rotation_hz:g} 转 / 秒    ·    画面逐相位慢放",16,DARK)
    d.line((621,111,1077,111),fill=TEAL,width=1)
    for y,title,one,two in [
        (125,"瞬时投影","单个相位","正反面交替转向眼前"),
        (356,"有限曝光",f"窗口  {ms:g} ms","积累窗口内的每次投影")]:
        label(d,630,y+69,title,23,DARK,"bold")
        label(d,631,y+109,one,16,RED)
        label(d,631,y+143,two,13,DARK)
        d.line((815,y+109,1073,y+109),fill=TEAL,width=1)
    d.line((622,348,1076,348),fill=TEAL,width=1)
    d.line((622,592,1076,592),fill=TEAL,width=1)
    label(d,624,604,"线轴幻盘  /  光学纸玩具",14,DARK)
    return frame


def make_film(out, tmp, art_dir, hz, ms, samples):
    fps, phase_steps, nper = 24, 48, 120
    proc = subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y",
        "-f","rawvideo","-pix_fmt","rgb24","-s","1104x640","-r",str(fps),"-i","-",
        "-an","-threads","2","-c:v","libx264","-crf","20","-preset","veryfast",
        "-pix_fmt","yuv420p","-movflags","+faststart",str(out/"tide-post.mp4")],stdin=subprocess.PIPE)
    try:
        for scene in SCENES:
            layers = [raster(art_dir/f"{scene['id']}-{s}.svg",tmp/f"art-{s}.png",640) for s in "ab"]
            base = film_base(scene,layers,hz,ms)
            faces = [disc(layer,190) for layer in layers]
            cache = []
            for j in range(phase_steps):
                p = math.tau*j/phase_steps
                instant = project(faces,p,PALE)
                integrated = exposure(faces,p,hz,ms,samples,PALE)
                cache.append((instant,integrated))
            for i in range(nper):
                f = base.copy()
                instant, integrated = cache[i % phase_steps]
                f.paste(instant,(850,135)); f.paste(integrated,(850,366))
                d = ImageDraw.Draw(f)
                label(d,933,607,f"相位   {(i%phase_steps)*360/phase_steps:05.1f}°",14,DARK)
                d.rectangle((621,634,621+455*i/(nper-1),638),fill=RED)
                if i == 4:
                    f.save(out/f"still-{scene['id']}.jpg",quality=90)
                proc.stdin.write(f.tobytes())
    finally:
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg did not write the film")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("all","print","film"), nargs="?", default="all")
    ap.add_argument("--out",type=Path,default=ROOT/"output")
    ap.add_argument("--art",type=Path,default=ROOT/"art")
    ap.add_argument("--hz",type=float,default=8)
    ap.add_argument("--exposure-ms",type=float,default=110)
    ap.add_argument("--samples",type=int,default=32)
    a = ap.parse_args()
    if not math.isfinite(a.hz) or not 0 < a.hz <= 30:
        ap.error("--hz must be in (0, 30]")
    if not math.isfinite(a.exposure_ms) or not 0 <= a.exposure_ms <= 500:
        ap.error("--exposure-ms must be between 0 and 500")
    turns = a.hz*a.exposure_ms/1000
    if not max(8,math.ceil(turns*16)) <= a.samples <= 1024:
        ap.error("--samples requires ≥8, ≥16 per exposed revolution, maximum 1024")
    for program in ["inkscape"] + (["pdfunite"] if a.mode in ("all","print") else []) + (["ffmpeg"] if a.mode in ("all","film") else []):
        if not shutil.which(program): ap.error("missing executable "+program)
    a.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        if a.mode in ("all","print"): make_print(a.out,Path(tmp),a.art)
        if a.mode in ("all","film"): make_film(a.out,Path(tmp),a.art,a.hz,a.exposure_ms,a.samples)
    print(a.out.resolve())


if __name__ == "__main__":
    main()
