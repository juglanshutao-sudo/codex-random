"""Produce the self-contained single-sided A4 edition. Run from any directory."""
from pathlib import Path

import fitz

from paint import Board, CREAM, DEEP, INK, MM, PAPER, RED, SEA, TEAL, YELLOW, scene, rgb
from story import SCENES

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"edition"/"half-platform.pdf"
X,Y=28.5,32
CW,CH=240,144
FACE_Y=6
FONT=fitz.Font(fontname="cjk")
NUM=fitz.Font(fontname="hebo")


def rect(x,y,w,h):
    return fitz.Rect(x*MM,y*MM,(x+w)*MM,(y+h)*MM)


def text(p,x,y,s,size=4.1,color=INK,roman=False):
    f=NUM if roman else FONT
    p.insert_font(fontname="Num" if roman else "Han",fontbuffer=f.buffer)
    p.insert_text((x*MM,y*MM),s,fontname="Num" if roman else "Han",fontsize=size*MM,color=rgb(color))


def split(s,width,size):
    rows=[]; part=""
    for char in s:
        if part and FONT.text_length(part+char,fontsize=size)>width and char not in "。，？！、」；":
            rows.append(part);part=""
        part+=char
    return rows+[part]


def para(p,x,y,s,w,size=4.1,lead=6.7,color=INK):
    for ln in split(s,w,size):
        text(p,x,y,ln,size,color); y+=lead
    return y


def crop(p,x,y,w,h):
    b=Board(p)
    for xx,sx in [(x,-1),(x+w,1)]:
        for yy,sy in [(y,-1),(y+h,1)]:
            b.line([(xx+sx*.7,yy),(xx+sx*4,yy)],INK,.23)
            b.line([(xx,yy+sy*.7),(xx,yy+sy*4)],INK,.23)


def heading(p, tag, title, side):
    b=Board(p)
    b.rect(15,9,3,10,RED)
    text(p,21,13,tag,3.2,TEAL,True)
    text(p,21,20,title,5.4)
    text(p,217,18,side,3.2,TEAL)


def calibration(p):
    b=Board(p)
    b.line([(X,192),(X+50,192)],INK,.33)
    for f in range(0,51,5):
        b.line([(X+f,192),(X+f,190 if f%10==0 else 191)],INK,.33)
    text(p,X,198,"50 mm  /  实长标尺",3.0,TEAL)
    text(p,146,195,"A4 横向  ·  单面  ·  原尺寸 100%  ·  沿十字裁切",3.6,INK)


def paste_art(p,arts,num,x,y,w,h):
    p.show_pdf_page(rect(x,y,w,h),arts,num-1)


def stop_marks(p,b,num,back):
    d=SCENES[num-1]["move"]
    if not d: return
    # The rear has a horizontally mirrored mark. Both coincide through paper.
    xx=d if back else CW-d
    b.poly([(xx-2.3,0),(xx+2.3,0),(xx,4)],YELLOW if not back else RED)
    b.line([(xx,0),(xx,3.4)],INK,.36)
    b.poly([(xx-1.8,CH),(xx+1.8,CH),(xx,CH-3)],YELLOW if not back else RED)


def make_art():
    arts=fitz.open()
    for num in range(1,7):
        p=arts.new_page(width=240*MM,height=144*MM)
        scene(Board(p),num)
    return arts


def card(doc,arts,phys,back):
    p=doc.new_page(width=297*MM,height=210*MM)
    b=Board(p,X,Y)
    if not back:
        heading(p,f"HALF PLATFORM   /   PLATE {phys:02d}","半张月台  ·  "+SCENES[phys-1]["title"],f"图 {phys}  ／  观众面")
        paste_art(p,arts,phys,X,Y,CW,CH)
        stop_marks(p,b,phys,False)
    else:
        n=phys%6+1
        st=SCENES[n-1]
        heading(p,f"HALF PLATFORM   /   VERSO {phys:02d}",f"把这张背稿贴在图 {phys} 后面",f"背 {phys}  ／  演员面")
        b.rect(0,0,CW,CH,PAPER); b.rect(0,0,4,CH,TEAL)
        stop_marks(p,b,phys,True)
        text(p,X+10,Y+13,f"图 {n} 正在窗中",5,TEAL)
        text(p,X+10,Y+26,st["title"],8.2)
        # The rails cover the first and last 6 mm of the trimmed card.
        # Keep the physical ID in the actor's same sightline as the cue.
        b.rect(171,7.5,58,21.5,"#f0deba")
        text(p,X+174,Y+20.5,"手中背卡",4.4,TEAL)
        text(p,X+207,Y+24.2,f"{phys:02d}",12.4,INK,True)
        b.line([(10,32),(229,32)],SEA,.4)
        y=Y+43
        for voice,words in st["lines"]:
            text(p,X+10,y,voice,3.9,TEAL)
            y=para(p,X+23,y,words,139,4.45,7.3)+2
        if y>Y+126: raise ValueError(f"Actor text spills on back {phys}: {y}")
        paste_art(p,arts,n,X+168,Y+40,61,36.6)
        text(p,X+168,Y+83,f"抽图 {n}  ／  本幕 {st['time']} 秒",3.65,TEAL)
        if st["move"]:
            text(p,X+167,Y+97,str(st["move"]),10.8,RED,True)
            text(p,X+190,Y+96,"mm",4,RED,True)
            text(p,X+168,Y+105,f"停 {st['hold']} 秒",4.5)
        else: text(p,X+168,Y+96,"全抽" if n==5 else "遮窗闭幕",5.2,RED)
        b.line([(10,115),(229,115)],SEA,.45)
        para(p,X+10,Y+124,st["action"],214,4.0,6.3)

    crop(p,X,Y,CW,CH);calibration(p)


def stage(doc):
    p=doc.new_page(width=297*MM,height=210*MM)
    b=Board(p); x=28.5;y=20
    text(p,28.5,12,"半张月台  /  舞台面框及背轨   ·   剪外边，挖内窗",4.6)
    b.rect(x,y,240,156,DEEP);b.rect(x+4,y+12,232,132,PAPER)
    b.rect(x+235,y+68,5,20,PAPER)
    text(p,x+210,y+81,"右侧拇指口 →",3.1,TEAL)
    text(p,x+65,y+72,"剪去这片；可沿中间折起剪一个起刀口。",4.9,TEAL)
    text(p,x+62,y+83,"框背上下各垫 6 毫米宽纸条，给卡堆留厚度。",4.1,TEAL)
    text(p,x+80,y+94,"正面朝观众，向观众右边出卡。",4.1,TEAL)
    text(p,x+96,y+5.7,"半 张 月 台",3.5,CREAM)
    text(p,x+75,y+154,"半 张 月 台   /   末 班 之 后",3.4,CREAM)
    b.poly([(x+236,y+2),(x+240,y+2),(x+240,y+5)],YELLOW)
    for yy in (180,193):
        b.rect(x,yy,240,12,TEAL)
        b.line([(x,yy+6),(x+240,yy+6)],CREAM,.25)
        text(p,x+65,yy+5,"背轨 240 × 12 mm  /  靠近外缘的半边接垫条",3.7,CREAM)
        b.poly([(x,yy),(x+3,yy),(x,yy+3)],YELLOW)


def guide(doc):
    p=doc.new_page(width=297*MM,height=210*MM)
    b=Board(p)
    heading(p,"HALF PLATFORM   /   STAGE BOOK","装台和开场","演出用本  ／  四分钟")
    instructions=[
        ("01  印与裁","第 1—12 页为六组正背。单面、实长打印；先量每页 50 mm 标尺。每组沿十字裁为 240 × 144 mm，合贴后压平。每张的页首都朝上，从侧边翻面应仍能正读。"),
        ("02  做纸框","把第 13 页贴硬纸后剪框、挖窗，剪通右沿拇指口。背面上下边缘各贴一条 240 × 6 mm 垫条。用余纸叠出略厚于六卡的深度，再贴 12 mm 宽背轨。两轨之间留空，演员从后方看背稿。"),
        ("03  试滑","把卡从观众右侧装进槽，推齐左边；在左侧绕框贴两小段胶带当挡头。卡要能逐张滑过。过紧加厚垫条，过松加薄纸衬。背轨的最左端，从演员看就是停点指针。"),
        ("04  开场","观众从前看到图 1，演员从后看到背 6。演员左手向自己的左边抽当前前卡。看抽出纸卡上边的红三角，其尖线到达背轨左端就停。抽出后不翻转，塞到堆尾，再读新背。"),
    ]
    y=35
    for head,words in instructions:
        text(p,19,y,head,5.6,TEAL);y=para(p,19,y+9,words,145,3.95,6.3)+9
    b.rect(177,30,105,154,DEEP)
    text(p,184,43,"排演计时",6,CREAM)
    t=0
    for i,st in enumerate(SCENES,1):
        timed=lambda t:f"{t//60}:{t%60:02d}"
        text(p,184,54+i*12,f"{timed(t)}–{timed(t+st['time'])}   图 {i}    {st['title']}",3.8,CREAM)
        t+=st['time']
    para(p,184,142,"表内含对白、侧移、插尾及静默。先走无声场，再按表朗读；末幕用手帕遮窗复位。",89,3.8,6.5,CREAM)
    text(p,19,185,"错序时先遮窗",4.9,TEAL)
    para(p,19,192,"摊开看「手中背卡」，按 1 到 6 由前到后装好。先不揭窗，逐张抽到堆尾，手中应依次看到 01、02、03、04、05、06。六次后开窗。",260,3.9,6.1)


def main():
    arts=make_art()
    doc=fitz.open()
    for i in range(1,7):
        card(doc,arts,i,False)
        card(doc,arts,i,True)
    stage(doc);guide(doc)
    doc.set_metadata({"title":"半张月台 · 抽片纸芝居","author":"Folding Wharf / P12","subject":"Six plates and a four-minute performance score"})
    doc.subset_fonts()
    OUT.parent.mkdir(parents=True,exist_ok=True)
    doc.save(OUT,garbage=4,deflate=True,no_new_id=True)
    print(f"{OUT.name}: {len(doc)} A4 landscape pages")


if __name__=="__main__":
    main()
