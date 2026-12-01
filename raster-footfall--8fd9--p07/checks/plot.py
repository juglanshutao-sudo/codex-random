"""按 inspect、pixel、locate 的真实结果绘制旋转图幅的检收示意。"""
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
cmd = [sys.executable, str(root/"footfall.py"), "--world", str(root/"examples/tilted.pgw"), "--size","24","16"]
def output(*args):
    return json.loads(subprocess.check_output(cmd + list(args), text=True))
r = output("inspect")
box = r["bounds_xy"]
corners = list(r["outer_corners_xy"].values())
sheet = Image.new("RGB",(1040,690),"#f5f4ef")
draw = ImageDraw.Draw(sheet)
face = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
bold = face.replace("Regular","Bold")
def label(pos,text,size=18,fill="#263b3c",weight=False):
    draw.text(pos, text, fill=fill,font=ImageFont.truetype(bold if weight else face,size))
def screen(point):
    x,y = point
    return 69+(x-box[0])*7.4, 176+(box[3]-y)*7.4
def dash_line(p,q):
    from math import dist
    length = dist(p,q)
    for i in range(0,int(length),12):
        seg = [(p[0]+(q[0]-p[0])*t/length,p[1]+(q[1]-p[1])*t/length)
               for t in (i,min(i+6,length))]
        draw.line(seg,fill="#b67f39",width=2)
label((50,28),"图幅落界",38,weight=True)
label((52,91),"同一个外包框，只有斜线以内的点落在图幅上。",21)
draw.line((50,144,992,144), fill="#9faeaa",width=2)
bx = [screen(p) for p in [(box[0],box[3]),(box[2],box[3]),(box[2],box[1]),(box[0],box[1])]]
for p,q in zip(bx,bx[1:]+bx[:1]): dash_line(p,q)
poly=[screen(p) for p in corners]
draw.polygon(poly, fill="#cce1d7")
def map_point(i,j):
    x0,a,b,y0,d,e = r["gdal_geotransform"]
    return screen((x0+a*i+b*j,y0+d*i+e*j))
for i in range(1,24):
    draw.line((map_point(i,0),map_point(i,16)),fill="#adcbbf")
for j in range(1,16):
    draw.line((map_point(0,j),map_point(24,j)),fill="#adcbbf")
draw.line(poly+[poly[0]],fill="#326755",width=3)
for pos,point in [((12,2),"内"), ((-1,10),"外")]:
    if point=="内":
        item=output("pixel",str(pos[0]),str(pos[1]))
    else:
        item=output("locate","400005","3800020")
    x,y=screen(item["xy"])
    draw.ellipse((x-5,y-5,x+5,y+5),fill="#164e46" if item["inside"] else "#ac642d")
    label((x+8,y-16),point,17)
label((721,182),"旋转及错切样本",25,weight=True)
label((722,237),"图像尺寸",16)
label((722,267),"24 × 16 像元",23,weight=True)
label((722,331),"一个像元的平面面积",16)
label((722,362),"6.5 原坐标单位²",23,weight=True)
label((722,426),"图中纵横使用相同比例",16)
label((722,461),"绿色轮廓   四个图像外角",16)
label((722,491),"棕色虚线   坐标外包框",16)
label((50,625),"资料来源   随附 tilted.pgw 与 tilted.png     /     数值输出   footfall.py inspect、pixel 和 locate",17)
sheet.save(root/"evidence/footprint.png")
