"""Publish an illustrated Gregorian almanac and reversibly read its dated staves."""
import argparse
import calendar
from datetime import date
import json
from pathlib import Path
import sys
import fitz
from cipher import encode_date, decode_date
from journal import LEAVES
from printwork import (PAPER, INK, RUST, TIDE, WASH, box, diamond, engraving,
                       glyph, lines, txt)

FONT = fitz.Font("cjk")
W,H = 595,842
DAY_NAMES = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")


def leaf(doc, w=W, h=H):
    p=doc.new_page(width=w,height=h)
    p.insert_font(fontname="Han",fontbuffer=FONT.buffer)
    box(p,0,0,w,h,PAPER)
    return p


def chinese(p,x,y,s,size=10,color=INK):
    txt(p,x,y,s,size,"Han",color)


def header(p,year,running):
    txt(p,35,35,"FERRY ARCHIVE   /   "+str(year),9,"cobo",TIDE)
    txt(p,401,35,running,9,"cobo",TIDE)
    lines(p,[[(35,44),(560,44)]],INK,.75)


def footer(p,left,right):
    lines(p,[[(35,794),(560,794)]],INK,.65)
    txt(p,35,812,left,9,"cour",TIDE)
    txt(p,455,812,right,9,"cobo",TIDE)


def cover(p,year):
    header(p,year,"TWELVE RIVER PLATES")
    chinese(p,35,94,"四 向 书 历",25,RUST)
    txt(p,32,168,"The Ferry",83,"tiro")
    txt(p,32,245,"Keeper's Almanac",72,"tiit")
    engraving(p,(35,277,525,246),7,12)
    txt(p,35,577,str(year),55,"tiro")
    chinese(p,35,608,"渡口守尺人的十二则水记",18)
    chinese(p,35,642,"守尺人记录了一年水位。渡口拆了，他把尺带回家。",12)
    chinese(p,35,665,"每月一枚菱印，标着他藏下的十二个字母。",12)
    txt(p,35,710,"One stave for a date. Twelve notches for a letter.",16,"tiit",TIDE)
    glyph(p,516,598,year,10,RUST)
    txt(p,489,649,"YEAR STAVE",8,"cobo",RUST)
    footer(p,"RIVER LEDGER  /  AN ILLUSTRATED ALMANAC","TITLE LEAF")


def legend(p,year):
    header(p,year,"READER'S KEY")
    chinese(p,35,85,"读印法",22,RUST)
    txt(p,32,145,"How to read a stave",53,"tiit")
    chinese(p,35,182,"日期写作两位月、两位日。整本取同一日历年，纵笔由四角共用。",13)
    txt(p,35,216,"01    THE FOUR POSITIONS",10,"cobo",TIDE)
    glyph(p,164,308,1231,19)
    txt(p,37,263,"TENS",9,"cobo",RUST)
    chinese(p,37,282,"日十位",12)
    txt(p,228,263,"UNITS",9,"cobo",RUST)
    chinese(p,228,282,"日个位",12)
    txt(p,37,339,"THOUSANDS",9,"cobo",RUST)
    chinese(p,37,358,"月十位",12)
    txt(p,228,339,"HUNDREDS",9,"cobo",RUST)
    chinese(p,228,358,"月个位",12)
    txt(p,338,293,"12 / 31",42,"tiro")
    chinese(p,338,321,"下左 1，下右 2，得十二月。",13)
    chinese(p,338,347,"上左 3，上右 1，得三十一日。",13)
    lines(p,[[(35,391),(560,391)]],TIDE,.6)
    txt(p,35,419,"02    TEN DIGIT PATTERNS",10,"cobo",TIDE)
    for n in range(10):
        x=55+n*53
        glyph(p,x,466,n,6.3)
        txt(p,x-3,501,str(n),12,"cobo")
    chinese(p,35,532,"图中只看右上角。向左翻得十位，向下翻得百位，两次翻得千位。",12)
    chinese(p,35,554,"0 为空角。4 只有上挑斜笔，5 另有顶横封口。",13)
    lines(p,[[(35,584),(560,584)]],TIDE,.6)
    diamond(p,43,615,5)
    txt(p,56,619,"03    THE SEALED LETTER",10,"cobo",RUST)
    chinese(p,35,650,"每月找一枚菱印，读出日期的上两角，再把日数换成字母。",13)
    chinese(p,35,676,"A = 1，B = 2，依次至 Z = 26。十二页合读，按 4 / 3 / 5 断词。",12)
    chinese(p,35,720,"闰年二月的最后一天用双短线标出。室外插画中尺上的红线标记水面。",11)
    footer(p,"READ IN MONTH ORDER  /  JANUARY TO DECEMBER","KEY  /  00")


def grid(p,year,m,weekstart,x,y,w,rh,scale,small=False):
    cell=w/7
    for col in range(7):
        txt(p,x+cell*(col+.5)-9,y,DAY_NAMES[(weekstart+col)%7],8,"cobo",TIDE)
    weeks=calendar.Calendar(weekstart).monthdayscalendar(year,m)
    for row,week in enumerate(weeks):
        top=y+8+row*rh
        lines(p,[[(x,top),(x+w,top)]],WASH,.75)
        for col,d in enumerate(week):
            if not d:
                continue
            cx=x+(col+.5)*cell
            cy=top+rh/2
            sealed=d==LEAVES[m-1][3]
            glyph(p,cx,cy,100*m+d,scale,RUST if sealed else INK)
            if sealed:
                diamond(p,cx-2*scale-7,cy,2.8)
            if (m,d)==(2,29):
                lines(p,[[(cx+2*scale+4,cy-1.6),(cx+2*scale+9,cy-1.6)],
                         [(cx+2*scale+4,cy+1.6),(cx+2*scale+9,cy+1.6)]],RUST,1)
    lines(p,[[(x,y+8+len(weeks)*rh),(x+w,y+8+len(weeks)*rh)]],WASH,.75)


def month_page(p,year,m,weekstart):
    name,han,level,sealed,story=LEAVES[m-1]
    header(p,year,f"FIELD JOURNAL  /  {m:02}")
    txt(p,32,116,calendar.month_name[m],66,"tiro")
    chinese(p,450,104,han,27,RUST)
    engraving(p,(35,141,525,192),m,level)
    txt(p,35,359,name,20,"tiit")
    reading=f"GAUGE  {level:02} / 12" if m < 11 else ("STAVE IN STORAGE" if m==11 else "STAVE AT HOME")
    txt(p,403,356,reading,11,"cobo",TIDE)
    chinese(p,35,389,story,12)
    grid(p,year,m,weekstart,35,435,525,49,5.65)
    diamond(p,40,765,4)
    chinese(p,51,770,"当月信印",12,INK)
    chinese(p,342,770,"读印法见书册第 2 页 →",15,INK)
    if m==2 and calendar.isleap(year):
        chinese(p,135,770,"双短线为闰日",12,INK)
    footer(p,"THE FERRY KEEPER'S ALMANAC",f"PLATE  /  {m:02}")


def broadside(p,year,weekstart):
    txt(p,47,57,"THE FERRY ARCHIVE   /   WALL EDITION",14,"cobo",TIDE)
    chinese(p,917,60,"四 向 书 历",30,RUST)
    txt(p,43,144,"The Ferry Keeper's Almanac",81,"tiit")
    engraving(p,(48,176,1094,192),7,12)
    txt(p,48,420,str(year),44,"tiro")
    chinese(p,180,410,"渡口守尺人的十二则水记",22)
    txt(p,805,410,"THE FERRY DISTRICT",13,"cobo",TIDE)
    for m,(_,han,_,_,_) in enumerate(LEAVES,1):
        col,row=(m-1)%3,(m-1)//3
        x,y=48+col*372,454+row*245
        lines(p,[[(x,y),(x+349,y)]],INK,.9)
        txt(p,x,y+34,calendar.month_name[m],31,"tiro")
        chinese(p,x+296,y+31,han,17,RUST)
        grid(p,year,m,weekstart,x,y+56,349,28.5,3.4,True)
    lines(p,[[(48,1440),(1141,1440)]],INK,1.3)
    txt(p,48,1484,"A key to the watermarks",34,"tiit")
    for n in range(10):
        x=62+n*45
        glyph(p,x,1531,n,5.5)
        txt(p,x-3,1566,str(n),11,"cobo")
    chinese(p,48,1602,"依右上角字形翻向其余三角。0 为空角。",16)
    glyph(p,584,1515,1231,10)
    chinese(p,632,1505,"上左为日十，上右为日个；下左为月十，下右为月个。",17)
    chinese(p,632,1540,"例图读作 12 月 31 日。双短线标出闰日。",17)
    diamond(p,639,1574,4)
    chinese(p,654,1581,"依月份读菱印日期，按 A = 1 至 Z = 26 换字母。",17)
    chinese(p,632,1616,"十二字母按 4 / 3 / 5 分词，可读出守尺人的信。",17)
    txt(p,48,1649,"WALL PLATE   /   CISTERCIAN DATE STAVES",12,"cobo",TIDE)


def field_card(p):
    """One-sided A4 insert. Fold the unprinted faces together for an A5 two-face key."""
    txt(p,35,35,"FERRY ARCHIVE   /   FIELD KEY",10,"cobo",TIDE)
    txt(p,475,35,"SIDE  A",10,"cobo",TIDE)
    lines(p,[[(35,45),(560,45)]],INK,.7)
    chinese(p,35,86,"四角译码尺",31)
    chinese(p,35,110,"选中所在角，横向比笔形，到栏顶读数。四行已经翻好方向。",13)
    positions=[("日个位","右上",1),("日十位","左上",10),
               ("月个位","右下",100),("月十位","左下",1000)]
    for n in range(10):
        x=128+45.3*n
        txt(p,x-4,142,str(n),15,"cobo",RUST)
    for i,(label,corner,place) in enumerate(positions):
        y=177+i*57
        lines(p,[[(35,y-23),(560,y-23)]],TIDE,.55)
        chinese(p,35,y,label,14)
        chinese(p,35,y+16,corner,10,TIDE)
        for n in range(10):
            glyph(p,128+45.3*n,y,n*place,6.5)
    chinese(p,35,392,"0 为空角。4 有一条斜笔，5 的斜笔和顶横围成三角。",13)
    fold=[[(a,421),(min(560,a+7),421)] for a in range(35,560,13)]
    lines(p,fold,RUST,.8)
    chinese(p,35,443,"单面印刷，沿虚线向背面折。",10,TIDE)
    txt(p,475,443,"SIDE  B",10,"cobo",TIDE)
    chinese(p,35,491,"守尺人的收信簿",30)
    chinese(p,35,519,"每月抄下菱印的日数，再依 A=1 至 Z=26 换成字母。",14)
    txt(p,35,544,"A=1     E=5     J=10     O=15     T=20     Z=26",13,"cobo",TIDE)
    month=1
    for row,count in enumerate((4,3,5)):
        y=576+row*83
        chinese(p,35,y+22,"日数",11)
        chinese(p,35,y+44,"字母",11)
        for col in range(count):
            x=98+col*94
            chinese(p,x,y,f"{month:02} 月",12,RUST)
            lines(p,[[(x,y+23),(x+64,y+23)],[(x,y+45),(x+64,y+45)]],TIDE,.7)
            month+=1
    chinese(p,35,819,"顺次读三行，便是木尺留给下一位读者的话。",13)


def save_doc(doc,path,title):
    doc.set_metadata({"title":title,"author":"Ferry Archive / 四向书历"})
    doc.subset_fonts()
    doc.save(path,garbage=4,deflate=True,no_new_id=True)
    doc.close()


def publish(year,week_start,out):
    if not 1<=year<=9999:
        raise ValueError("year must be 1..9999")
    out.mkdir(exist_ok=True,parents=True)
    weekstart={"monday":0,"sunday":6}[week_start]
    doc=fitz.open()
    cover(leaf(doc),year)
    legend(leaf(doc),year)
    for m in range(1,13):
        month_page(leaf(doc),year,m,weekstart)
    for page_number in range(2,14):
        doc[page_number].insert_link({"kind":fitz.LINK_GOTO,"page":1,
            "from":fitz.Rect(335,746,559,785),"to":fitz.Point(0,45)})
    book=out/"book.pdf"
    save_doc(doc,book,f"{year} · The Ferry Keeper's Almanac")
    doc=fitz.open()
    broadside(leaf(doc,1190,1684),year,weekstart)
    save_doc(doc,out/"wall.pdf",f"{year} · Wall almanac")
    doc=fitz.open()
    field_card(leaf(doc))
    save_doc(doc,out/"field-key.pdf","四角译码尺 · Field key")
    with fitz.open(book) as doc:
        for i,name in [(0,"cover"),(3,"february")]:
            doc[i].get_pixmap(matrix=fitz.Matrix(1.45,1.45)).save(out/(name+".png"))
    print(f"{year}  {week_start}  {365+calendar.isleap(year)} dates  {out}")


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    cmd=parser.add_subparsers(dest="command",required=True)
    pub=cmd.add_parser("publish")
    pub.add_argument("--year",type=int,default=2028)
    pub.add_argument("--week-start",choices=["monday","sunday"],default="monday")
    pub.add_argument("--out",type=Path,default=Path("edition"))
    enc=cmd.add_parser("encode",help="write a date as a JSON array of geometric strokes")
    enc.add_argument("date")
    dec=cmd.add_parser("decode",help="read strokes as JSON on stdin; provide the page year")
    dec.add_argument("year",type=int)
    args=parser.parse_args(argv)
    try:
        if args.command=="publish":
            publish(args.year,args.week_start,args.out)
        elif args.command=="encode":
            print(json.dumps(encode_date(date.fromisoformat(args.date))))
        else:
            print(decode_date(args.year,json.load(sys.stdin)).isoformat())
    except (ValueError, OSError) as e:
        parser.exit(2,f"{parser.prog}: {e}\n")


if __name__=="__main__":
    main()
