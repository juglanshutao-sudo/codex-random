"""Independent CLI and PCM checks for sequential edits and causality."""
from array import array
import csv
from fractions import Fraction as F
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

ROOT = Path(sys.argv[1]).resolve()
def cli(script, *args, code=0):
    proc = subprocess.run([sys.executable,'-B',str(ROOT/script),*map(str,args)],capture_output=True,text=True,timeout=90)
    assert proc.returncode == code, (proc.returncode,proc.stderr)
    return proc.stdout if code == 0 else proc.stderr
def read(p):
    return json.loads(p.read_text())
def write(p,obj):
    p.write_text(json.dumps(obj))
def samples(p,channels):
    with wave.open(str(p),'rb') as w:
        assert (w.getnchannels(),w.getframerate(),w.getsampwidth())==(channels,16000,2)
        a = array('h',w.readframes(w.getnframes()))
    if sys.byteorder!='little':
        a.byteswap()
    return a
def where(t):
    return round(F(t)*960000/149)
def check_pair(left,right,pair):
    cli('rehearsal.py','compare',left,right,pair)
    report=read(pair/'alignment.json')
    a,b=(samples(p/'preview.wav',1) for p in (left,right))
    ab=samples(pair/'audition.wav',2)
    assert ab[::2] == a+array('h',[0])*max(0,len(b)-len(a))
    assert ab[1::2] == b+array('h',[0])*max(0,len(a)-len(b))
    common=min(len(a),len(b))
    changes=[i for i in range(common) if a[i]!=b[i]]
    assert report['shared_changed_frames']==len(changes)
    assert report['left_only_frames']==len(a)-common and report['right_only_frames']==len(b)-common
    assert report['common_prefix_frames']==(changes[0] if changes else common)
    f=report['first_pcm_change']
    assert bool(changes)==bool(f)
    if changes:
        i=changes[0]
        assert (f['frame'],F(f['seconds']),f['left_sample'],f['right_sample'])==(i,F(i,16000),a[i],b[i])
        for p, name in [(left,'left_notes'),(right,'right_notes')]:
            with (p/'notes.csv').open() as file:
                candidates=[r for r in csv.DictReader(file) if int(r['first_frame'])<=i<int(r['stop_frame'])]
            keys=('section','role','cycle','note','request','at','end','voice','pitch','level')
            assert f[name]==[{k:r[k] for k in keys} for r in candidates]
    by_mark={0,len(a),len(b)}
    for p in (left,right):
        by_mark.update(where(e['at']) for e in read(p/'decisions.json')['log'] if e['kind'] in ('lock','enter'))
    bounds=sorted(by_mark)
    assert [(w['start_frame'],w['stop_frame']) for w in report['windows']]==list(zip(bounds,bounds[1:]))
    for w in report['windows']:
        start,stop=w['start_frame'],w['stop_frame']
        diffs=[(i,abs(a[i]-b[i])) for i in range(start,min(stop,common)) if a[i]!=b[i]]
        assert w['first_changed']==(diffs[0][0] if diffs else None)
        assert w['last_changed']==(diffs[-1][0] if diffs else None)
        assert w['peak_difference']==max([d for i,d in diffs],default=0) and w['shared_changed_frames']==len(diffs)
    return report,changes

def main(root):
    score=dict(title='异周期三段',start='A',bpm=149,sections={
        'A':dict(length=3,pickup=0,notes=[[0,3,54,'bass',40]]),
        'B':dict(length='7/6',pickup='2/3',notes=[['-1/2','1/3',81,'reed',66],[0,1,60,'bell',69]]),
        'C':dict(length=1,pickup='3/4',notes=[['-1/4','1/4',75,'knock',50],[0,1,74,'reed',65]])},
        routes={'A':{'B':[2,1]},'B':{'C':['1/2',0]}})
    trace={'end':4,'requests':[['1/3','B'],['3/2','C']]}
    sp,rp=root/'score.json',root/'trace.json'
    write(sp,score)
    write(rp,trace)
    a,b,c,d=(root/key for key in 'abcd')
    cli('cueweave.py',sp,rp,a)
    trace=read(a/'requests.json')
    trace['requests'][0][0]='107/320' # 1/960 beat later
    write(rp,trace)
    cli('cueweave.py',a/'score.json',rp,b)
    for path,rid,target in [(a,'R1',('1/3','1/3','0','1','1/3','0','1/3','1')),
                             (b,'R1',('107/320','107/320','0','1','1/3','1/960','4/3','2')),
                             (b,'R2',('3/2','2','2','2','5/4','3/4','29/12','19/6'))]:
        why=json.loads(cli('rehearsal.py','explain',path,rid))
        plan=why['plans'][0]
        keys=('evaluated','source_enter','first_gate','latest_request_for_first_gate','shortfall','start','enter')
        values=(why['issued'],*(plan[k] for k in keys))
        assert values==target and why['outcome']=='entered', (rid, values, target)
        print('explain',path.name,rid,values)
    ab,delta=check_pair(a,b,root/'ab')
    assert where('1/2') < delta[0] < where('1/2')+5
    first=ab['first_pcm_change']
    assert [(n['section'],n['role'],n['note']) for n in first['left_notes']]==[('A','body','1'),('B','pickup','1')]
    assert [(n['section'],n['role'],n['note']) for n in first['right_notes']]==[('A','body','1')]
    print('request edit, earliest changed frame, samples, total changed',delta[0],first['left_sample'],first['right_sample'],len(delta))
    score=read(b/'score.json')
    score['sections']['B']['notes'][0][-1]=23
    write(sp,score)
    cli('cueweave.py',sp,b/'requests.json',c)
    assert (b/'decisions.json').read_bytes()==(c/'decisions.json').read_bytes()
    bc,delta=check_pair(b,c,root/'bc')
    lo,hi=where('3/2'),where('11/6')
    assert lo < delta[0] < lo+5 and hi-5 <= delta[-1] < hi
    first=bc['first_pcm_change']
    assert [n['level'] for n in first['left_notes']]==['40','66']
    assert [n['level'] for n in first['right_notes']]==['40','23']
    print('level edit, half-open score window, measured range, count, first samples',(lo,hi),(delta[0],delta[-1]),len(delta),(first['left_sample'],first['right_sample']))
    trace=read(c/'requests.json')
    trace['end']='13/3'
    write(rp,trace)
    cli('cueweave.py',c/'score.json',rp,d)
    cd,delta=check_pair(c,d,root/'cd')
    assert cd['right_only_frames']==where('13/3')-where(4)
    print('duration edit, original frames, right extension, shared changed',where(4),cd['right_only_frames'],len(delta))
    # Actual second-generation take can be reopened, while a stale level edit is detected.
    final=root/'reopened'
    cli('cueweave.py',d/'score.json',d/'requests.json',final)
    assert all((final/p.name).read_bytes()==p.read_bytes() for p in d.iterdir()) and len(list(d.iterdir()))==6
    score=read(c/'score.json')
    score['sections']['B']['notes'][0][-1]=99
    write(c/'score.json',score)
    err=cli('rehearsal.py','compare',b,c,root/'stale',code=2)
    assert 'differs from replay' in err and not (root/'stale').exists()
    print('stale rejected, six files replayed')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp:
        main(Path(temp))
