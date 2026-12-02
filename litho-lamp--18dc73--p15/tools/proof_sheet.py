"""Compose a print proof from the exported files and the synthetic coupon readings."""
import csv
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
edition = root / "demo/heron"
report = json.loads((edition / "report.json").read_text())
paper = Image.new("RGB", (1370, 1040), "#f4f1e8")
draw = ImageDraw.Draw(paper)
ink, muted, rule = "#203234", "#526665", "#afb8ae"

def text(x, y, value, size, face="sans", color=ink):
    paths = {"serif": "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
             "sans": "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
             "mono": "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"}
    font = ImageFont.truetype(paths[face], size, index=0 if face == "mono" else 2)
    draw.text((x, y), value, font=font, fill=color, anchor="lt")

def panel(path, xy, size, sampling):
    with Image.open(path) as im:
        paper.paste(im.convert("RGB").resize(size, sampling), xy)

text(48,29,"透光浮雕制版",20)
text(1025,31,"LITHOPHANE  /  PLATE PROOF",17,"mono",muted)
draw.line((48,67,1321,67), fill=ink, width=2)
text(44,90,"夜鹭",68,"serif")
text(224,116,"Night heron",34,"serif",muted)
text(1012,115,"单色平板   /   七阶示范标定",22)
panel(root/"evidence/studio.png",(48,182),(636,564),Image.Resampling.LANCZOS)
text(48,761,"斜光下的浮雕面与七阶试片",22)
text(48,800,"78 × 103.5 mm    /    网格步距 0.75 mm    /    STL 实体渲染",16,"sans",muted)

draw.line((716,182,716,822), fill=rule)
for x, title, caption, source, sample in [
        (753,"背光预测","由导出网格恢复厚度",root/"evidence/stl-readback.png",Image.Resampling.BICUBIC),
        (1047,"目标裁切位置","与原图逐像素对齐",edition/"clipping.png",Image.Resampling.NEAREST)]:
    text(x,186,title,29,"serif")
    text(x,231,caption,17,"sans",muted)
    draw.rectangle((x,272,x+272,630), fill=ink)
    panel(source,(x+5,277),(263,348),sample)
text(753,655,"原稿线性透光目标 · 有效区间含两端",20)
low, high = report["usable_linear_transmission"]
legend = [("clipped_dark","过暗",f"< {low:.2f}"),("in_range","可达",f"{low:.2f} – {high:.2f}"),
          ("clipped_bright","过亮",f"> {high:.2f}")]
for i,(key,label,interval) in enumerate(legend):
    y = 704+i*40
    draw.rectangle((754,y,777,y+21),fill=tuple(report["clipping_map"]["rgb"][key]),outline=muted)
    text(792,y,label,18)
    text(930,y,interval,17,"mono",muted)
    text(1125,y,f"{report[key]:,} px",17,"mono")

draw.line((48,845,1321,845), fill=ink, width=2)
text(48,871,"七阶试片",30,"serif")
text(48,923,"薄端 → 厚端",18,"sans",muted)
text(48,969,"合成读数",17,"sans",muted)
with (root/"examples/synthetic-readings.csv").open() as f:
    readings = list(csv.DictReader(f))
with (root/"examples/illustrative.csv").open() as f:
    curve = list(csv.DictReader(f))
for i, (row, point) in enumerate(zip(readings, curve)):
    x = 275 + 151*i
    draw.line((x-15,872,x-15,1003),fill=rule)
    text(x,872,f"{i+1:02d}   {float(row['thickness_mm']):.1f} mm",16,"mono")
    text(x,914,f"{float(point['transmission']):.0%}",28,"serif")
    text(x,969,f"信号 {row['signal']}",15,"sans",muted)
paper.save(root/"demo/proof.jpg", quality=93, optimize=True)
