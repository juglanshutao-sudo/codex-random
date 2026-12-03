"""Render the four layout studies, using sample content from case 01."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
img=Image.new("RGB",(1160,742),"#f1eee2")
d=ImageDraw.Draw(img)
f="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
serif="/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
ink="#253b31"; green="#23473d"; red="#985844"; muted="#737565"; line="#babba8"; paper="#faf6ea"
def txt(x,y,t,sz=14,col=ink,bold=False):
 d.text((x,y),t,font=ImageFont.truetype(serif if bold else f,sz,index=2),fill=col)
def box(x,y,w,h,fill=paper):
 d.rectangle((x,y,x+w,y+h),outline=line,fill=fill,width=1)
def head(x,y,title,desc):
 txt(x,y,title,23,bold=True);txt(x,y+36,desc,14,muted)
def panel(x,y):
 box(x,y,538,203);d.rectangle((x,y,x+538,y+25),fill=green);txt(x+10,y+2,"南浦寄存所　　案 01",13,"#f7ebc9")
txt(30,16,"遗嘱柜 · 四种桌面组织方式",30,bold=True);txt(31,67,"同一案情、相同第一轮底稿　/　点击对象与调证结果的距离",15,muted)
x,y=30,104
head(x,y,"关系板","初次操作：连线。便于表达最后归属，难以标记中途发生的交换。");y+=69;panel(x,y)
for ax,ay,bx,by in [(70,79,310,76),(70,131,310,76),(70,131,310,143)]: d.line((x+ax,y+ay,x+bx,y+by),fill=red,width=2)
for ax,ay,t in [(18,54,"沈黎"),(18,114,"许岚"),(298,54,"银壳怀表"),(298,122,"柜门铜钥")]:
 box(x+ax,y+ay,108,39);txt(x+ax+8,y+ay+6,t)
x,y=594,104
head(x,y,"逐页信件","初次操作：拆信。文字有连续性，切回底稿需要翻页。");y+=69;panel(x,y)
for i in range(3):box(x+84+i*9,y+39+i*6,332,119,"#ece8d7" if i<2 else paper)
txt(x+127,y+71,"第一封　铜钥暂存签",20,bold=True);txt(x+127,y+114,"第一轮结束时，铜钥登记在谁名下？")
txt(x+441,y+161,"翻页 →",14,red)
x,y=30,412
head(x,y,"法庭询问","初次操作：选受询人。角色鲜明，跨轮比对依赖玩家记忆。");y+=69;panel(x,y)
for i,t in enumerate(["修表师　沈黎","管账人　许岚","送件员　周翎"]):
 box(x+12,y+42+i*44,138,37,"#e5e7d9");txt(x+20,y+50+i*44,t)
txt(x+173,y+53,"询问管账人",20,bold=True);txt(x+173,y+99,"「你记得第一轮末，铜钥由谁保管？」",14);txt(x+330,y+151,"使用一枚调查印章",14,red)
x,y=594,412
head(x,y,"三联卷宗 · 采用","初次操作：对照底稿后调取物证。案情、证物与清册能相互参看。");y+=69;panel(x,y)
txt(x+12,y+37,"物证桌　 /　底稿　 /　结案书",15,bold=True)
for i,t in enumerate(["铜钥暂存签","听写蜡筒"]):
 box(x+13+i*137,y+74,126,106);txt(x+20+i*137,y+83,t,17,bold=True);txt(x+20+i*137,y+146,"调取 · 一印",13,red)
box(x+302,y+37,219,143,"#e4e7d8");txt(x+320,y+48,"起始清册",17,bold=True);txt(x+320,y+84,"怀表 — 沈黎");txt(x+320,y+111,"铜钥 — 许岚");txt(x+320,y+138,"校时簿 — 周翎")
img.save(Path(__file__).resolve().parent/"evidence"/"directions.png")
