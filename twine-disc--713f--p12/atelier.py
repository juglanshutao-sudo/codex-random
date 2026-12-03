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
    # Keep root styles, defs, and inherited paint when embedding an editable face.
    doc.set("width", "320")
    doc.set("height", "320")
    return ET.tostring(doc, encoding="unicode")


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
        # The upright triangle stays on the cut part and can be read after a half turn.
        c.append(f'<path d="M{cx-1.1} 52.4 l1.1 -1.8 1.1 1.8Z" fill="{RED}"/>')
        for sign in (-1, 1):
            x = cx + sign*41
            c.append(f'<circle cx="{x}" cy="92" r="1.25" stroke="{DARK}" fill="white" stroke-width=".3"/>')
            for dot in range(1 if sign == -1 else 2):
                c.append(f'<circle cx="{x-sign*(3.2+dot*1.05)}" cy="92" r=".32" fill="{RED}"/>')
        c.extend([txt(cx-41, 145, "单点", 2.65, anchor="middle"),
                  txt(cx+41, 145, "双点", 2.65, anchor="middle"),
                  txt(cx, 145, "横轴   ·   两孔中心距 82 mm", 3, anchor="middle")])
    # A half turn is depicted in profile between the two full-sized cutting circles.
    c.extend([txt(148.5,62,"粘前试翻",3.6,RED,anchor="middle",bold=True),
              '<g fill="none" stroke="#173d46" stroke-width=".45"><ellipse cx="148.5" cy="77" rx="8" ry="7"/>'
              '<ellipse cx="148.5" cy="92" rx="8" ry="1"/><ellipse cx="148.5" cy="107" rx="8" ry="7"/>'
              '<path d="M137 77h3m17 0h3m-23 15h23m-23 15h3m17 0h3"/>'
              '<path d="M160 80q8 5 2 11l.4 -2.5m-.4 2.5l2.5 -1" stroke="#b6482f"/></g>',
              txt(148.5,79.7,"A",3,anchor="middle"),txt(148.5,109.7,"B",3,anchor="middle"),
              '<path d="M147.3 74.2l1.2 -1.7 1.2 1.7z M147.3 104.2l1.2 -1.7 1.2 1.7z" fill="#b6482f"/>',
              txt(148.5,121,"沿横轴翻半圈",3,anchor="middle"),
              txt(148.5,127,"两面三角都朝上",3,anchor="middle")])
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
    # Fiducials are retained on the cut paper. The two pin holes admit the backdrop.
    mm = size / 94
    for sign in (-1,1):
        x, y = size/2 + sign*41*mm, size/2
        r = 1.25*mm
        draw.ellipse((x-r,y-r,x+r,y+r), fill=(0,0,0,0), outline=DARK,
                     width=max(1,round(.3*mm)))
        for i in range(1 if sign == -1 else 2):
            px = x-sign*(3.2+1.05*i)*mm
            rdot = .32*mm
            draw.ellipse((px-rdot,y-rdot,px+rdot,y+rdot),fill=RED)
    x = size/2
    draw.polygon([(x-1.1*mm,7.4*mm),(x,5.6*mm),(x+1.1*mm,7.4*mm)],fill=RED)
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
    d.rectangle((0,0,322,640), fill=DARK)
    label(d,25,31,"THE TIDE POST",20,GOLD,"italic")
    label(d,25,64,"潮汐来信",42,PAPER,"serif")
    d.line((25,125,297,125), fill=TEAL,width=1)
    label(d,26,147,"静态套合参考",20,PAPER,"bold")
    art = layers[0].copy()
    art.alpha_composite(layers[1])
    plate = disc(art,235)
    d.line((15,300,307,300),fill=GOLD,width=2)
    frame.paste(plate,(44,182),plate)
    label(d,26,445,scene["id"],24,GOLD,"italic")
    label(d,78,432,scene["name"],40,PAPER,"serif")
    label(d,25,496,scene["english"],23,GOLD,"italic")
    first, second = scene["line"].split("，")
    label(d,26,542,first+"，",19,PAPER)
    label(d,26,573,second,19,PAPER)
    label(d,343,27,"旋转观察",32,DARK,"serif")
    label(d,570,43,f"{rotation_hz:g} 转 / 秒   ·   展示 0.5 转 / 秒",17,DARK)
    label(d,948,45,scene["time"]+"  潮时",17,RED)
    d.line((345,91,1080,91),fill=TEAL,width=1)
    label(d,355,111,"瞬时投影",23,DARK,"bold")
    label(d,682,111,"有限曝光原图",23,DARK,"bold")
    label(d,684,414,f"曝光窗口  {ms:g} ms",17,RED)
    label(d,356,394,"纸盘的当前相位",17,DARK)
    d.line((345,436,1080,436),fill=TEAL,width=1)
    label(d,355,463,"墨迹局部",23,DARK,"serif")
    label(d,355,502,"从曝光原图中心裁出",17,DARK)
    label(d,355,536,"显示放大 1.7 倍",16,RED)
    label(d,355,566,"墨色增强 3 倍",16,RED)
    d.line((345,608,1080,608),fill=TEAL,width=1)
    label(d,350,619,"线轴幻盘   /   连续光 · 横轴投影",13,DARK)
    return frame


def ink_detail(image, scene_id):
    # Expand ink contrast relative to blank paper in sRGB for the labelled aid.
    # The raw panel uses 'image' verbatim. Crop around each drawing's working area.
    cx, cy = {"01":(143,149),"02":(150,149),"03":(155,147)}[scene_id]
    crop = np.asarray(image.crop((cx-107,cy-46,cx+107,cy+46)),np.float32)
    substrate = np.array([255,248,223],np.float32)
    boosted = np.clip(substrate + 3*(crop-substrate),0,255).astype("uint8")
    return Image.fromarray(boosted).resize((364,156),Image.Resampling.LANCZOS)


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
            faces = [disc(layer,278) for layer in layers]
            cache = []
            for j in range(phase_steps):
                p = math.tau*j/phase_steps
                instant = project(faces,p,PALE)
                integrated = exposure(faces,p,hz,ms,samples,PALE)
                cache.append((instant.resize((220,220),Image.Resampling.LANCZOS),integrated,ink_detail(integrated,scene["id"])))
            for i in range(nper):
                f = base.copy()
                instant, integrated, detail = cache[i % phase_steps]
                f.paste(instant,(390,158))
                f.paste(integrated,(722,136))
                f.paste(detail,(641,445))
                d = ImageDraw.Draw(f)
                label(d,926,617,f"相位   {(i%phase_steps)*360/phase_steps:05.1f}°",14,DARK)
                d.rectangle((345,637,345+735*i/(nper-1),639),fill=RED)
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
