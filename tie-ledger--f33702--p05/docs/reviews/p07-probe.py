import hashlib, json, subprocess, sys, zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
base=Path(sys.argv[1])
def cli(*args):
    p=subprocess.run([sys.executable,"-B",str(base/"tie_ledger.py"),"--json",*map(str,args)],capture_output=True,text=True)
    return p.returncode,json.loads(p.stdout or p.stderr)
def note(step,kind,chord=False):
    return '<note>'+('<chord/>' if chord else '')+'<pitch><step>'+step+'</step><octave>4</octave></pitch><duration>1</duration><tie type="'+kind+'"/><voice>1</voice><staff>2</staff></note>'
def build(*bars):
    pre='<attributes><divisions>1</divisions><staves>2</staves></attributes>'
    return '<score-partwise version="4.0"><part-list><score-part id="P"><part-name>Review</part-name></score-part></part-list><part id="P">'+''.join(f'<measure number="{i}">{pre if i==1 else ""}{bar}</measure>' for i,bar in enumerate(bars,1))+'</part></score-partwise>'
with TemporaryDirectory() as tmp:
    dest=Path(tmp)/"probe.xml"
    for name,b1,b2 in [
        ('staff reset','<attributes><transpose number="2"><chromatic>-2</chromatic></transpose></attributes>'+note('D','start'),'<attributes><transpose><chromatic>0</chromatic></transpose></attributes>'+note('C','stop')),
        ('2 starts, 1 stop',note('C','start')+note('C','start',True),note('C','stop')),
        ('1 start, 2 stops',note('C','start'),note('C','stop')+note('C','stop',True))]:
        dest.write_text(build(b1,b2))
        rc,r=cli(dest)
        print(name,rc,[(k,v["sounding_semitone"]) for k,v in r["locations"].items()],[(f["code"],f["severity"]) for f in r["findings"]])
    for f in sorted((base/"examples").glob("*.xml")):
        dat=f.read_bytes()
        rc,r=cli(f)
        print(f.name,hashlib.sha1(b"blob "+str(len(dat)).encode()+b"\0"+dat).hexdigest(),rc,len(r["chains"]),len(r["findings"]))
        if f.name.startswith('33k'):
            historic=json.loads((base/"evidence/arpeggio.json").read_text())
            print("bundled comparison matches:",historic["comparison"]==r["comparison"],"full report matches:",historic==r)
            print("missing persisted fields",r['chains'][0].keys()-historic['chains'][0].keys(),r['locations']['P1/m1/n1'].keys()-historic['locations']['P1/m1/n1'].keys())
        dest.write_text(json.dumps(r))
        assert json.loads(dest.read_text())==r
    z=Path(tmp)/"specified.mxl"
    with zipfile.ZipFile(z,'w') as bundle:
        bundle.writestr("META-INF/container.xml",'<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="t/score.xml" media-type="application/vnd.recordare.musicxml+xml"/></rootfiles></container>')
        bundle.writestr("t/score.xml",(base/"examples/33b-Spanners-Tie.xml").read_bytes())
    print("namespaced manifest equals published XML:",cli(z)==cli(base/"examples/33b-Spanners-Tie.xml"))
    dest.write_text('<invalid'); print("malformed XML",cli(dest))
