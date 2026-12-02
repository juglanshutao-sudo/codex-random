import csv, io, subprocess, sys, xml.etree.ElementTree as ET
from pathlib import Path
from os import environ
project = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
def note(step,d,voice):
    return f'<note><pitch><step>{step}</step><octave>4</octave></pitch><duration>{d}</duration><voice>{voice}</voice></note>'
def at(xml):
    return f'<attributes>{xml}</attributes>'
start = '<score-partwise version="4.0"><part-list><score-part id="P"><part-name>Two voices</part-name></score-part></part-list><part id="P">'
pre = '<measure number="1">'+at('<divisions>1</divisions>')+note('G',1,1)+'</measure>'
div = at('<divisions>2</divisions>')
v1 = note('C',2,1)+note('D',2,1)
v2 = note('E',3,2)+at('<transpose><diatonic>-1</diatonic><chromatic>-2</chromatic></transpose>')+note('F',1,2)
backup = '<backup><duration>4</duration></backup>'
def cli(path, *args):
    return subprocess.run([sys.executable,'-B',str(project/'concert_page.py'),str(path),*args],capture_output=True,text=True)
def score(layout):
    return start+pre+'<measure number="2">'+layout+'</measure></part></score-partwise>'
for name,layout in [('first-voice',div+v1+backup+v2),('second-voice',v1+backup+div+v2)]:
    path=out/(name+'.musicxml')
    path.write_text(score(layout))
    r=cli(path); assert r.returncode==0,(r.stderr)
    (out/(name+'.csv')).write_text(r.stdout)
    with (out/(name+'.csv')).open() as f:
        rows=[(v['voice'],v['written'],v['quarter_onset'],v['concert']) for v in csv.DictReader(f) if v['measure']=='2']
    print(name, rows)
for name,text,reason in [('mid-change',score(div+note('C',2,1)+at('<divisions>3</divisions>')),'mid-measure divisions'),
                         ('missing-chromatic',score(at('<transpose><diatonic>2</diatonic></transpose>')+v1),'missing chromatic'),
                         ('underflow',score(div+backup),'backup crosses')]:
    path=out/(name+'.musicxml'); path.write_text(text)
    r=cli(path); assert r.returncode==2 and not r.stdout and reason in r.stderr,(r.stderr)
    print(name,r.returncode,r.stderr.strip())
r=cli(out/'absent.xml'); assert r.returncode==2 and not r.stdout; print('missing file',r.returncode)
if len(sys.argv)>3:
    for edition in sorted(Path(sys.argv[3]).glob('*.musicxml')):
        if edition.stem not in {'MozartTrio','ActorPreludeSample'}: continue
        for label,args in [('notes',[]),('changes',['--changes'])]:
            r=cli(edition,*args); assert r.returncode==0
            path=out/(edition.stem+'-'+label+'.csv'); path.write_text(r.stdout)
        with (out/(edition.stem+'-notes.csv')).open() as f: notes=list(csv.DictReader(f))
        with (out/(edition.stem+'-changes.csv')).open() as f: changes=list(csv.DictReader(f))
        lookup={r['source']:r for r in changes}
        for r in notes:
            if r['source']:
                declaration=lookup[r['source']]
                assert declaration['part']==r['part'] and declaration['shift']==r['shift']
        print(edition.name,len(notes),len(changes),len({r['part'] for r in notes}),'pitched parts; all source joins')
