from pathlib import Path
from zipfile import ZipFile
import json,hashlib,subprocess,sys,xml.etree.ElementTree as E
work = Path(__file__).resolve().parent
old = Path("/tmp/review-research_methods/P05")
score = work / "pickup-mixed.musicxml"
score.write_text("""<score-partwise version="4.0"><part-list><score-part id="P"><part-name>Marimba</part-name></score-part></part-list><part id="P">
<measure number="0" implicit="yes"><attributes><divisions>4</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes>
<direction><direction-type><rehearsal>X</rehearsal></direction-type><offset>2</offset></direction>
<note><rest/><duration>3</duration></note></measure>
<measure number="1"><attributes><time><beats>3+2</beats><beat-type>8</beat-type></time></attributes></measure>
<measure number="2"><attributes><time><beats>3</beats><beat-type>4</beat-type></time></attributes>
<note><rest/><duration>6</duration></note><note><pitch><step>C</step><octave>4</octave></pitch><duration>6</duration></note></measure>
</part></score-partwise>""")
def invoke(path,*args):
    return subprocess.run([sys.executable,"-B","score_cues.py",str(path),*map(str,args)],capture_output=True)
for path,mark in [(old/"sparse.musicxml","A"),(score,"X")]:
    p=invoke(path,"--timing","--format","json")
    assert p.returncode==0,p.stderr
    row=next(r for r in json.loads(p.stdout) if r["mark"]==mark)
    print(path.name,hashlib.sha256(path.read_bytes()).hexdigest(),row)
    assert (row["mark_q"],row["entry_measure"],row["entry_q"],row["silent_bars"],row["wait_q"])==(
        ("2","2","0",0,"2") if mark=="A" else ("1/2","2","3/2",1,"17/4"))
bad=old/"unknown-encoding.musicxml"
archive=work/"bad.mxl"
with ZipFile(archive,"w") as z:
    z.writestr("META-INF/container.xml",'<container><rootfiles><rootfile full-path="main.xml"/></rootfiles></container>')
    z.writestr("main.xml",bad.read_bytes())
for path in [bad,archive]:
    target=work/"existing.csv"
    target.write_bytes(b"untouched")
    p=invoke(path,"-o",target)
    print(path.name,"rc",p.returncode,p.stderr.decode().strip(),"preserved",target.read_bytes()==b"untouched")
    assert p.returncode==2 and not p.stdout and b"Traceback" not in p.stderr and target.read_bytes()==b"untouched"
public=Path('/tmp/lab-r05/ActorPreludeSample.mxl')
with ZipFile(public) as z:
    scorexml=next(n for n in z.namelist() if n.endswith(('.musicxml','.xml')) and 'META-INF' not in n)
    dom=E.fromstring(z.read(scorexml))
    p3=next(p for p in dom.findall('part') if p.get('id')=='P3')
    measures=p3.findall('measure')
    repeat_19_24=[(i.get('number'),[n.findtext('duration') for n in i.findall('note')],[(v.findtext('beats'),v.findtext('beat-type')) for v in i.findall('attributes/time')]) for i in measures if int(i.get('number')) in range(19,25)]
    print("P3 raw 19-24",repeat_19_24)
    div=[(i.get('number'),i.findtext('attributes/divisions')) for i in measures if i.find('attributes/divisions') is not None]
    print("P3 divisions",div,"score root",scorexml)
p = invoke(public,"--timing","--format","json")
assert p.returncode==0,p.stderr
rows=json.loads(p.stdout)
for person in ("P3","P18"):
    r=next(row for row in rows if row["mark"]=="A" and row["part_id"]==person)
    print("real A",person,"bar",r["entry_measure"],"wait",r["wait_q"])
