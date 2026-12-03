"""Check timeline and acoustic stems against a separate full performance export."""
import csv
import json
from pathlib import Path
import struct
import sys
import tempfile
import wave

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from verify import check_export, invoke

def pcm(path):
    with wave.open(str(path)) as f:
        assert f.getparams()[:3] == (2,2,32000)
        return list(struct.iter_unpack('<hh', f.readframes(f.getnframes())))

def audit(d, scorepaths, section, solo, ab, tag):
    report = json.loads((ab/'comparison.json').read_text())
    joined = pcm(ab/'duet-ab.wav')
    stem = pcm(ab/f'{solo}-ab.wav')
    assert len(stem) == len(joined)
    rows = list(csv.DictReader((ab/'notes.tsv').open(), delimiter='\t'))
    assert len(rows) == 24
    starts = []
    for i,name in enumerate('AB'):
        score = json.loads(scorepaths[i].read_text())
        assert json.loads((ab/f'{name}.json').read_text()) == score
        folder = d/f'{tag}-{name}'
        invoke('render', scorepaths[i], folder)
        voices = check_export(folder)
        full = pcm(folder/'duet.wav')
        proof = json.loads((folder/'certificate.json').read_text())
        t0 = proof[(section-1)*2]['start']
        t1 = proof[section*2-1]['end']
        tempo = round(60_000_000 / score['bpm'])
        def frame(t):
            return round(t * tempo * 32000 / 480000000)
        a = 0 if i==0 else starts[0]+16000
        n = frame(t1)-frame(t0)
        starts.append(n)
        assert report['takes'][i]['clip_start_frame'] == a
        assert report['takes'][i]['clip_frames'] == n
        assert joined[a:a+n] == full[frame(t0):frame(t1)]
        assert any(x for lr in stem[a:a+n] for x in lr)
        for j,row in enumerate(rows):
            ch = j//12
            pitch, tick, end = voices[ch][(section-1)*12 + j%12]
            assert int(row[name+'_midi'])==pitch and int(row[name+'_pc'])==pitch%12
            assert int(row[name+'_tick'])==tick-t0 and int(row[name+'_gate_ticks'])==end-tick
            assert int(row[name+'_ab_frame'])==a+frame(tick)-frame(t0)
    assert joined[starts[0]:starts[0]+16000] == [(0,0)]*16000
    assert stem[starts[0]:starts[0]+16000] == [(0,0)]*16000
    assert len(joined) == sum(starts)+16000
    err = 0
    for (l,r), (sl,sr) in zip(joined,stem):
        # Invert the stereo matrix on the *mixed PCM* and test each solo channel.
        det = .93*.94 - .48*.47
        x = ((-.48*l+.93*r) if solo=='lower' else (.94*l-.47*r)) / det
        pl,pr = (.47,.94) if solo=='lower' else (.93,.48)
        err=max(err,abs(sl-pl*x),abs(sr-pr*x))
    assert err <= 2
    print(tag, 'solo', solo, 'section', section, 'A/B lengths', starts,
          'total', len(stem),'max stem error (PCM units)',round(err,3),
          'counts',report['changed_notes'])
    return report

def run():
    original, revised = [ROOT/'examples'/n for n in ('bridge.json','answer.json')]
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        dest = d/'study'
        print(invoke('compare',original,revised,1,dest))
        for file in dest.iterdir():
            assert file.read_bytes() == (ROOT/'examples'/'ab-study'/file.name).read_bytes()
        normal = audit(d,[original,revised],1,'lower',dest,'published')
        assert normal['changed_notes']=={'upper':6,'lower':12}
        assert all(x['preview_limits']==[] for x in normal['takes'])
        # Change tempo and the length of a preceding section; exercise absolute
        # frame rounding and compare a non-zero excerpt origin in each score.
        other = json.loads(original.read_text())
        other['bpm'] = 137
        other['sections'][0]['half_beats'] = [2,5]
        alt = d/'tempo.json'
        alt.write_text(json.dumps(other))
        new = d/'second'
        print(invoke('compare',original,alt,2,new,'--voice','upper'))
        audit(d,[original,alt],2,'upper',new,'unequal-tempos')
        same = d/'same'
        invoke('compare',original,original,2,same)
        r = json.loads((same/'comparison.json').read_text())
        assert r['changed_notes'] == {'upper':0,'lower':0}
        assert all(row['changed']=='=' for row in csv.DictReader((same/'notes.tsv').open(),delimiter='\t'))
        print('identical score: zero changed rows')
        other['row'] = other['row'][1:] + other['row'][:1]
        alt.write_text(json.dumps(other))
        print(invoke('compare',original,alt,1,d/'bad',success=False))
        print(invoke('compare',original,revised,8,d/'bad',success=False))
        print(invoke('compare',original,revised,1,dest,success=False))
        assert not (d/'bad').exists()

if __name__ == '__main__':
    run()
