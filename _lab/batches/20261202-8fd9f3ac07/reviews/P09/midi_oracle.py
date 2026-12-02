"""Run in the reviewed project. Compare SMF to a metallic eight-bell scale and hand swaps."""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv, json, subprocess, sys, struct

def vlq(data, i):
    value = 0
    while True:
        b = data[i]
        i += 1
        value = value*128 + (b & 127)
        if b < 128:
            return value,i

with TemporaryDirectory() as tmp:
    folder = Path(tmp)
    score = dict(stage=8,title='Hunt Major review',bpm=137,methods={'Hunt':{'pn':'x18'}},touch=[{'method':'Hunt','repeat':8}])
    inp,dest = folder/'score.json',folder/'score'
    inp.write_text(json.dumps(score))
    result = subprocess.run([sys.executable,'-B','tower.py','render',str(inp),str(dest)],capture_output=True)
    assert result.returncode==0, result.stderr
    rows = ['12345678']
    for r in range(16):
        prev = list(rows[-1])
        for j in range(r%2,7,2):
            prev[j:j+2] = prev[j:j+2][::-1]
        rows.append(''.join(prev))
    actual=list(csv.DictReader((dest/'rows.tsv').read_text().splitlines(),delimiter='\t'))
    assert [a['row'] for a in actual]==rows and len(set(rows[:-1]))==16 and rows[-1]==rows[0]
    smf=(dest/'touch.mid').read_bytes()
    assert struct.unpack('>4sIHHH4sI',smf[:22])==(b'MThd',6,0,1,480,b'MTrk',len(smf)-22)
    pos,clock,events=22,0,[]
    while pos<len(smf):
        delta,pos=vlq(smf,pos); clock+=delta
        tag=smf[pos]; pos+=1
        if tag==255:
            kind=smf[pos]; size,pos=vlq(smf,pos+1)
            if kind==81:
                assert int.from_bytes(smf[pos:pos+size],'big')==437956
            pos+=size
        elif tag==192:
            assert smf[pos]==14
            pos+=1
        else:
            events.append((clock,tag,smf[pos],smf[pos+1]))
            pos+=2
    notes={'1':60,'2':59,'3':57,'4':55,'5':53,'6':52,'7':50,'8':48}
    expected=[]
    for i,row in enumerate(rows):
        for place, bell in enumerate(row):
            onset=120*(8*i + (i+1)//2 + place)
            expected.extend([(onset,144,notes[bell],85),(onset+90,128,notes[bell],0)])
    assert events==expected
    print('Hunt Major, 16 changes, 17 rows, 136 note pairs, all pitches/ticks/velocities match, final off',events[-1][0])
    with open('examples/classroom/rows.tsv') as stream:
        rows=list(csv.DictReader(stream,delimiter='\t'))
    for r in (10,12,22,24,34,36):
        print('SBS change',r,rows[r]['stroke'],rows[r]['row'],repr(rows[r]['call']))
