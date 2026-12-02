import csv,hashlib,json,math,subprocess,sys,wave
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
d=Path.cwd()
src=next(d.glob('*p15'))
def read(path):
    p=subprocess.run(['ffmpeg','-v','error','-i',path,'-f','s16le','-'],capture_output=True,check=True)
    return np.frombuffer(p.stdout,dtype='<i2').astype(np.int32)
def table(path):
    with path.open() as f:return list(csv.DictReader(f))
def call(script,*args):subprocess.run([sys.executable,'-B',src/script,*args],capture_output=True,check=True)
def frame(mark):return math.ceil(F(mark)*24000)
with TemporaryDirectory(dir=d) as temp:
    tmp=Path(temp)
    authored=tmp/'review.vgs'; authored.write_text('title review\nseed 11\nvowel clear 400 1800 3000\n0 clear 200 .5 1 0\n.030000001 clear 210 .6 1 0\n.10001 clear 200 .5 1 0\n')
    call('vowel_glass.py',authored,tmp/'own')
    times=[F(r['seconds']) for r in table(tmp/'own'/'trace.csv')]
    count=len(read(tmp/'own'/'voice.wav'))
    assert count==2401 and times==sorted(set(times)) and F('.030000001') in times and F('.03') in times
    assert (F(count-1,24000)<times[-1]<=F(count,24000))
    print('original counterexample frames',count,'distinct marks',len(times),'.03/.030000001 present')
    a=src/'examples/after-the-kiln.vgs';b=src/'examples/after-the-kiln-bright.vgs'
    call('vowel_glass.py',b,tmp/'bfull')
    full_a=read(src/'performance/voice.wav');full_b=read(tmp/'bfull'/'voice.wav')
    for label,start,end,bscore in [('delivered','.34','1.32',b),('shifted','.485003','1.315001',b),('control','.485003','1.315001',a)]:
        out=tmp/label; call('compare.py',a,bscore,start,end,out)
        if label=='delivered':
            for fn in ('audition.wav','cue.json','comparison.csv'):assert (out/fn).read_bytes()==(src/'audition'/fn).read_bytes()
        q=json.loads((out/'cue.json').read_text())
        assert (q['a_score_sha256'],q['b_score_sha256'])==tuple(hashlib.sha256(p.read_bytes()).hexdigest() for p in [a,bscore])
        snd=read(out/'audition.wav')
        lo,hi=frame(start),frame(end); size=hi-lo
        assert q['excerpt_frames']==size and q['source_first_frame']==lo and q['source_stop_frame']==hi
        assert q['b_start_frame']==size+7200 and (snd[size:size+7200]==0).all() and len(snd)==2*size+7200
        weights=np.ones(size)
        for i in range(120):weights[i]=weights[size-1-i]=(1-math.cos(math.pi*i/120))/2
        want_a=np.rint(full_a[lo:hi]*weights).astype('int32')
        want_b=np.rint((full_a if bscore==a else full_b)[lo:hi]*weights).astype('int32')
        np.testing.assert_array_equal(snd[:size],want_a)
        np.testing.assert_array_equal(snd[size+7200:],want_b)
        diff=want_a-want_b
        assert int((diff!=0).sum())==q['changed_samples'] and np.isclose(float(np.sqrt(np.mean((diff/32768)**2))),q['difference_rms'])
        rows=table(out/'comparison.csv')
        seconds=[F(r['score_seconds']) for r in rows]; assert seconds==sorted(set(seconds)) and seconds[0]==F(start) and seconds[-1]==F(end)
        for r in rows:
            pos=frame(r['score_seconds'])-lo
            assert (int(r['a_frame']),int(r['b_frame']))==(pos,pos+size+7200)
        focus=next(r for r in rows if F(r['score_seconds'])==F('.88'))
        assert F(focus['a_base_hz'])==F(focus['b_base_hz'])==F('146.83') and F(focus['a_f2_hz'])==850 and F(focus['b_f2_hz'])==(850 if bscore==a else 2270)
        print(label,'frames',len(snd),'excerpt',size,'trace rows',len(rows),'changed',q['changed_samples'],'RMS',q['difference_rms'],'all PCM samples exact')
