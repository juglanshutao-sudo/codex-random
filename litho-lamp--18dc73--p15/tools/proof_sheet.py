"""Compose the proof sheet from the actual studio render and STL readback."""
import csv
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
report = json.loads((root/"demo/heron/report.json").read_text())
paper = Image.new("RGB",(1256,966),"#f4f1e8")
draw = ImageDraw.Draw(paper)
ink, muted, accent, rule = "#203234","#526665","#a45b37","#c0c5bb"

def text(x,y,s,sz,kind="sans",color=ink):
    paths = {"serif":"/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
             "sans":"/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
             "mono":"/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"}
    font = ImageFont.truetype(paths[kind],sz,index=2 if kind!="mono" else 0)
    draw.text((x,y),s,font=font,fill=color,anchor="lt")

text(44,28,"透光浮雕制版",19)
text(950,32,"LITHOPHANE  /  PLATE PROOF",16,"mono",muted)
draw.line((44,67,1212,67),fill=ink,width=2)
text(43,89,"夜鹭",74,"serif")
text(242,120,"Night heron",37,"serif",muted)
text(853,119,"单色平板   /   七阶示范标定",21)
render = Image.open(root/"evidence/studio.png").convert("RGB").resize((770,689),Image.Resampling.LANCZOS)
paper.paste(render,(44,186))
text(44,889,"斜光下的浮雕面与七阶标定片",22,"sans")
text(44,928,"Blender 读取 STL 后渲染   ·   78 × 103.5 mm   ·   网格间距 0.75 mm",17,"sans",muted)

draw.line((845,186,845,942),fill=rule)
text(875,189,"背光预测",30,"serif")
text(877,237,"从导出网格读取各采样点厚度",17,"sans",muted)
panel = Image.open(root/"evidence/stl-readback.png").convert("L").resize((236,312),Image.Resampling.BICUBIC)
panel = Image.merge("RGB",(panel,panel,panel))
draw.rectangle((875,277,1211,613),fill="#253739")
paper.paste(panel,(925,289))
text(875,639,"厚度与透光率",26,"serif")
with (root/"examples/illustrative.csv").open() as f:
    values = [(float(row["thickness_mm"]),float(row["transmission"])) for row in csv.DictReader(f)]
def xy(t,r):
    return (round(927+(t-.8)/2.4*259),round(803-r*120))
for val in (0,.5,1):
    x,y = xy(.8,val)
    draw.line((x,y,1186,y),fill=rule)
    text(875,y-6,str(round(val*100))+"%",12,"mono",muted)
coords = [xy(*p) for p in values]
draw.line(coords,fill=accent,width=3)
for x,y in coords:
    draw.ellipse((x-4,y-4,x+4,y+4),fill=accent)
text(919,816,"0.8",14,"mono",muted)
text(1148,816,"3.2 mm",14,"mono",muted)
draw.line((875,853,1211,853),fill=rule)
text(875,873,f"过暗 {report['clipped_dark']:,}   /   过亮 {report['clipped_bright']:,} 像素",19)
text(875,921,"标定数据为合成示例，实物未测。",16,"sans",muted)
paper.save(root/"demo/proof.jpg",quality=90,optimize=True)
