"""Render the four alternative layout studies at the same scale. Pillow only."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
B=Path(__file__).resolve().parents[1]
canvas=Image.new("RGB",(1000,700),"#e9e8dd")
d=ImageDraw.Draw(canvas)
def font(n,b=False):
    return ImageFont.truetype("/usr/share/fonts/opentype/noto/Noto%sCJK-%s.ttc"%("Serif" if b else "Sans","Bold" if b else "Regular"),n,index=2)
def box(x,y,w,h,color): d.rectangle((x,y,x+w,y+h),fill=color)
def text(x,y,s,n,col="#263e32",b=False): d.text((x,y),s,font=font(n,b),fill=col)
def sheet(x,y,w,h):
    box(x,y,w,h,"#f9f2e4")
    for j,s in enumerate(["夜色  从  窗前","轻轻  漫过  昨日","谁  记下  灯"]):
        text(x+w*.12,y+h*(.12+j*.24),s,int(w*.09),"#223d34",True)
for i,(title,cap) in enumerate([("A   标本台","读态一次只看一张，序列在右"),("B   裁切桌","先看展开刀模，再查诗句"),("C   并置书墙","多张读本同时陈列"),("D   分镜带","逐步翻折，动作优先")]):
    x=15+(i%2)*492;y=12+(i//2)*342;box(x,y,478,327,"#f7f4e9");text(x+13,y+8,title,20,b=True);text(x+13,y+43,cap,14);x+=14;y+=77
    if i==0:
        box(x,y,303,226,"#243f39");sheet(x+56,y+34,195,145)
        for j,s in enumerate(["展开","左折","右折","左 → 右","右 → 左"]):
            box(x+316,y+j*42,124,35,"#dcd9c8" if j!=3 else "#ba5943");text(x+325,y+4+j*42,s,14)
    if i==1:
        box(x,y,444,153,"#d1d6c7")
        for j in range(3):
            box(x+15+j*137,y+34,132,84,"#fcf8ed")
            for k in range(4):
                if (j+k)%3:box(x+24+j*137+k%2*65,y+42+k//2*37,34,22,"#d1d6c7")
        text(x+5,y+175,"正面刀线      背版对位      读本",17)
    if i==2:
        box(x,y,442,215,"#4e685a")
        for j in range(4):sheet(x+10+(j%2)*218,y+9+(j//2)*104,197,93)
    if i==3:
        box(x,y,444,65,"#29473f");text(x+10,y+13,"展开     →     左翼     →     右翼",20,"#f6f3e4")
        for j in range(3):sheet(x+j*147,y+83,140,110)
canvas.save(B/"evidence/directions.png")
