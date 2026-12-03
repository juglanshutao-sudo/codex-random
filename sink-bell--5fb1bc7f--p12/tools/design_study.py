"""Render four original thumbnails with the same sample duet."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
OUT = Path(__file__).resolve().parents[1] / "evidence/directions.png"
im=Image.new("RGB",(1000,600),"#e5e2d9")
d=ImageDraw.Draw(im)
sans="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
serif="/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
def label(x,y,s,size=15,c="#213d34",face=sans):
    d.text((x,y),s,font=ImageFont.truetype(face,size),fill=c)
def line(points,c,w=2):
    d.line(points,fill=c,width=w)
def circle(x,y,r,fill):
    d.ellipse((x-r,y-r,x+r,y+r),fill=fill)
def net(nodes,c,fill,ink):
    for i,j in [(0,1),(0,2),(1,2)]:
        line([nodes[i],nodes[j]],c,2)
    for (x,y),s in zip(nodes,"ABS"):
        circle(x,y,17,fill); label(x-6,y-10,s,16,ink)
for x,y,c in [(8,8,"#f2eee3"),(506,8,"#192733"),(8,305,"#c9d7df"),(506,305,"#3c3f3b")]:
    d.rounded_rectangle((x,y,x+485,y+284),radius=8,fill=c)
label(26,23,"01   SCORE DESK",18,face=serif)
d.rectangle((27,60,307,225),fill="#e0e5d3")
net([(82,108),(247,108),(165,180)],"#83957d","#214b3d","#fff3dd")
label(324,73,"Duet",27,face=serif);label(324,121,"Target     1   1");label(324,155,"Actual     1   ·")
d.rectangle((27,240,470,272),fill="#244a3b");label(42,246,"COIN TRAY      A  x0          B  x1",14,"#f0cf95")
label(526,23,"02   OSCILLOSCOPE",18,"#ace4da");line([(530,137),(562,137),(577,81),(591,170),(605,137),(671,137),(681,104),(695,154),(708,137),(952,137)],"#84e9cd",3)
label(532,62,"sink pulse  /  beat 02",14,"#9db3b4");net([(580,215),(703,215),(642,256)],"#79b8aa","#83d4bf","#182c29")
label(754,210,"A  +1    B  +1",16,"#aae0d2")
label(27,320,"03   TICKET ROLL",18,"#333c51",serif)
for i,tag in enumerate(["01  Deposit A","02  Deposit B","03  Final stock"]):
    x=29+i*146;d.rectangle((x,369,x+132,554),fill="#f5f0e4",outline="#84939c")
    label(x+8,380,tag,13);line([(x+8,413),(x+119,413)],"#82919a")
    if i!=2: label(x+21,430,"1",51,"#3d5867",serif);label(x+10,516,"sink receipt",12)
    else: label(x+8,451,"A1  B0",20);label(x+8,516,"verify",12)
label(526,320,"04   BELL FOUNDRY",18,"#f4c785",serif)
net([(613,427),(865,427),(738,521)],"#b89b73","#ba8f57","#352a1f")
for x in [613,865]:line([(x,370),(x,408)],"#ae9d87",3)
label(527,554,"cast A    cast B",13,"#eadbc0");label(823,554,"score:  1 / 1",13,"#eadbc0")
im.save(OUT)
