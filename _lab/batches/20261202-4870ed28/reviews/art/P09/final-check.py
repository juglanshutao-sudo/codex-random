"""Read actual date geometry from published PDF. No project module imports."""
import calendar
from pathlib import Path
import subprocess, sys, tempfile
import fitz

ROOT = next(Path(__file__).resolve().parents[6].glob("cloister-almanac--*"))
CALENDAR = calendar.Calendar(0)
def signature(points):
    return frozenset(tuple(sorted((tuple(a),tuple(b)))) for a,b in points)
def quad(path, center_x, center_y, scale, sx, sy):
    pts = []
    for symbol, a, b in path["items"][1:]:
        assert symbol == "l"
        x0,y0 = round((a.x-center_x)/scale)*sx, round((a.y-center_y)/scale)*sy
        x1,y1 = round((b.x-center_x)/scale)*sx, round((b.y-center_y)/scale)*sy
        if min(x0,x1)>=0 and max(y0,y1)<0:
            pts.append(((x0,y0),(x1,y1)))
    return signature(pts)
def glyphs(page, ymin, ymax, ht):
    for obj in page.get_drawings():
        if not obj["color"] or not obj["items"] or not ymin<obj["rect"].y0<ymax: continue
        row=obj["items"][0]
        if row[0]!="l": continue
        a,b=row[1:]
        if abs(a.x-b.x)<.01 and abs(b.y-a.y-ht)<.02:
            yield obj,a.x,(a.y+b.y)/2
def read(book,year,weekstart):
    message=[]; total=0
    with fitz.open(book) as doc:
        assert len(doc)==14
        alphabet={}
        for i,(obj,x,y) in enumerate(sorted(glyphs(doc[1],440,460,6*6.3),key=lambda z:z[1])):
            alphabet[quad(obj,x,y,6.3,1,1)]=i
        assert len(alphabet)==10
        card_path=book.parent/"field-key.pdf"
        with fitz.open(card_path) as card:
            assert len(card)==1 and tuple(card[0].rect)==(0.,0.,595.,842.)
            lines=card[0].get_drawings()
            assert any(len(line["items"])>30 and abs(line["rect"].y0-421)<.01 for line in lines)
            row_maps=[]
            for k,(sx,sy) in enumerate(((1,1),(-1,1),(1,-1),(-1,-1))):
                height=177+57*k
                glyphrow=sorted(glyphs(card[0],height-22,height-17,39),key=lambda z:z[1])
                assert len(glyphrow)==10
                chart={quad(obj,x,y,6.5,sx,sy):n for n,(obj,x,y) in enumerate(glyphrow)}
                assert chart==alphabet
                row_maps.append(chart)
            print("field card 4 x 10 distinct row entries, fold at 421/842pt; rows match reader key")
        for month in range(1,13):
            pg=doc[month+1]
            assert "读印法见书册第2页" in "".join(pg.get_text().split())
            dates={}
            for obj,x,y in glyphs(pg,440,730,6*5.65):
                digits=[table[quad(obj,x,y,5.65,sx,sy)] for table,(sx,sy) in zip(reversed(row_maps),((-1,-1),(1,-1),(-1,1),(1,1)))]
                mm=10*digits[0]+digits[1]; day=10*digits[2]+digits[3]
                assert mm==month
                loc=round((y-467.5)/49), round((x-72.5)/75)
                week=calendar.Calendar(weekstart).monthdayscalendar(year,month)
                assert week[loc[0]][loc[1]]==day and day not in dates
                dates[day]=loc
                if obj["color"][0]>.55: message.append(chr(64+day))
            assert len(dates)==calendar.monthrange(year,month)[1]
            total+=len(dates)
        print(book.name,year,["Monday","Sunday"][bool(weekstart)],total,"dated staves; sealed letter","".join(message))
    assert "".join(message)=="KEEPTHEMARKS"
read(ROOT/"edition"/"book.pdf",2028,0)
with fitz.open(ROOT/"edition"/"wall.pdf") as wall:
    assert len(wall)==1 and wall[0].rect.width==1190
    print("wall sheet",wall[0].rect)
with tempfile.TemporaryDirectory() as td:
    subprocess.run([sys.executable,"-B","almanac.py","publish","--year","2100","--week-start","sunday","--out",td],cwd=ROOT,check=True)
    read(Path(td)/"book.pdf",2100,6)
for y in (2028,2100):
    strokes=subprocess.check_output([sys.executable,"-B","almanac.py","encode","2028-02-29"],cwd=ROOT)
    cm=subprocess.run([sys.executable,"-B","almanac.py","decode",str(y)],input=strokes,capture_output=True,cwd=ROOT)
    print("Leap day in",y,cm.returncode,(cm.stdout or cm.stderr).decode().strip())
    assert (cm.returncode==0)==(y==2028)
