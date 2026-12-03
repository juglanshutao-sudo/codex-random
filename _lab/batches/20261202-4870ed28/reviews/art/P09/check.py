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
        for i,(obj,x,y) in enumerate(sorted(glyphs(doc[1],440,460,6*4.7),key=lambda z:z[1])):
            alphabet[quad(obj,x,y,4.7,1,1)]=i
        assert len(alphabet)==10
        for month in range(1,13):
            pg=doc[month+1]
            dates={}
            for obj,x,y in glyphs(pg,440,730,6*4.4):
                digits=[alphabet[quad(obj,x,y,4.4,sx,sy)] for sx,sy in ((-1,-1),(1,-1),(-1,1),(1,1))]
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
