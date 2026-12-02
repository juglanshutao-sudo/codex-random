"""Decode fresh practice and general SMFs and cross-check with independent clock."""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv,json,subprocess,sys

def scan(data):
    i=22; tick=0; result=[]
    def number():
        nonlocal i
        v=0
        while True:
            b=data[i]; i+=1; v=128*v+(b&127)
            if b<128: return v
    while i<len(data):
        tick+=number()
        tag=data[i]; i+=1
        if tag==255:
            kind=data[i]; i+=1
            size=number(); value=data[i:i+size]; i+=size
            result.append((tick,tag,kind,value))
        else:
            size=1 if tag>>4 in (12,13) else 2
            value=data[i:i+size]; i+=size
            result.append((tick,tag,*value))
    return result

def verify(bundle,follow,cues):
    rows=list(csv.DictReader((bundle/'rows.tsv').read_text().splitlines(),delimiter='\t'))
    practice=list(csv.DictReader((bundle/'practice.tsv').read_text().splitlines(),delimiter='\t'))
    expected=list(zip(cues,['single','bob','single']))
    assert [(i,r['say']) for i,r in enumerate(rows) if r['say']]==expected
    assert [(i,r['call']) for i,r in enumerate(rows) if r['call']]==[(12,'single'),(24,'bob'),(36,'single')]
    for standard in [False,True]:
        seq=scan((bundle/('touch.mid' if standard else 'practice.mid')).read_bytes())
        spoken=[(t,q.decode()) for t,status,typ,q in (x for x in seq if len(x)==4 and x[1]==255) if typ==7]
        ticks=[120*(6*r+(r+1)//2+int(rows[r]['say_place'])-1) for r in cues]
        assert spoken==list(zip(ticks,['single','bob','single']))
        hits=[e for e in seq if e[1] in (144,145)]
        assert len(hits)==222
        for i,(r,p) in enumerate(zip(rows,practice)):
            j=r['row'].index(follow)
            assert int(p['place'])==j+1 and p['strike_after']==(r['row'][j-1] if j else '领头')
            for k,bell in enumerate(r['row']):
                tick=120*(6*i+(i+1)//2+k)
                focus=(bell==follow and not standard)
                assert hits[6*i+k]==(tick,144+focus,[57,55,53,52,50,48][int(bell)-1],85 if standard else 106 if focus else 52)
        drums=[e[0] for e in seq if e[1]==153]
        assert drums==([] if standard else ticks)
    print('rows, cues and MIDI',follow,cues,ticks,'222 pitches/onsets/relative levels checked')
with TemporaryDirectory() as td:
    d=Path(td)
    for case,delta,place,follow in [('original',2,2,'6'),('modified',3,5,'3')]:
        score=json.loads(Path('examples/classroom.json').read_text())
        score['methods']['PB']['announce']={'rows_before':delta,'place':place}
        path=d/(case+'.json'); path.write_text(json.dumps(score)); out=d/case
        subprocess.run([sys.executable,'-B','tower.py','render',path,out,'--follow',follow],check=True)
        verify(out,follow,[12-delta,24-delta,36-delta])
