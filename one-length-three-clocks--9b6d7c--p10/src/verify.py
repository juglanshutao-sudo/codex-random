"""Decode product files and compare to independently computed pulse positions."""
import csv
import hashlib
import json
import subprocess
import tempfile
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt
from score import ROOT, read_score

def read_wav(path):
    with wave.open(str(path),'rb') as f:
        assert (f.getnchannels(),f.getsampwidth(),f.getframerate()) == (2,2,24000)
        return np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,2)

def verify():
    audio=ROOT/'audio'
    out=ROOT/'evidence'
    pcm=read_wav(audio/'01-one-length.wav')
    rate=24000
    assert pcm.shape==(120*rate,2)
    actual_peak=int(np.abs(pcm.astype(np.int32)).max())
    assert 27500 < actual_peak < 32000
    assert np.abs(pcm[-240:].astype(float)).max()<8
    with (out/'events.csv').open() as file:
        manifest=list(csv.DictReader(file))
    observed_rows={(int(r['bar']),int(r['lane']),int(r['tick']),r['stroke'],int(r['frame'])) for r in manifest}
    chart=[line for line in (ROOT/'input/chart.txt').read_text().splitlines() if line and not line.startswith('#')]
    derived=set()
    bar_start=0
    for number,line in enumerate(chart,1):
        quarter=12000 if 15<=number<=38 else 18000
        for lane,voice in enumerate(line.split('|')):
            for token in voice.split():
                if token=='-':
                    continue
                tick=int(token.rstrip('+. !'))
                mark=token[-1] if not token[-1].isdigit() else 'x'
                derived.add((number,lane,tick,mark,bar_start+tick*quarter//6))
        bar_start+=4*quarter
    assert derived==observed_rows and len(manifest)==len(derived)
    assert bar_start==len(pcm)
    reports=[]
    for label,start,old,new in [('02-lend',36,.75,.5), ('03-return',84,.5,.75)]:
        clean=read_wav(audio/(label+'.wav'))
        assert np.array_equal(clean,pcm[start*rate:(start+12)*rate])
        comparison=read_wav(audio/(label+'-count.wav'))
        assert len(comparison)==rate*25 and not comparison[12*rate:13*rate].any()
        # Remove the attenuated reference and find click-bearing blocks in each pass.
        for offset,period in [(0,old),(13,new)]:
            delta=comparison[offset*rate:(offset+12)*rate,1] - np.rint(clean[:,1]*.72)
            energy=np.max(np.abs(delta.reshape(-1,rate//100)),axis=1)
            starts=np.flatnonzero((energy>400)&~np.r_[False,energy[:-1]>400])
            np.testing.assert_array_equal(starts,np.arange(0,1200,round(100*period)))
    mono=pcm.astype('float64').mean(axis=1)
    for tag,lane,first,last,step,band in [('rule',1,36,45.5,.5,[490,740]),('pedal',2,84,95.25,.75,[56,220])]:
        isolated=sosfilt(butter(3,band,fs=rate, btype='bandpass',output='sos'),mono)
        official={r[-1] for r in derived if r[1]==lane}
        for expected in np.arange(first,last+.01,step):
            center=round(expected*rate)
            assert center in official
            # Search the attack of a band-limited signal, threshold scaled to local peak.
            window=isolated[center-720:center+720]
            bins=np.sqrt(np.mean(window.reshape(-1,24)**2,axis=1))
            threshold=.15*np.max(bins[30:60])
            prior=max(bins[:25])
            assert prior<threshold, (tag,expected,prior,threshold)
            attack=int(np.flatnonzero(bins>threshold)[0])-30
            assert -1<=attack<=12,(tag,expected,attack)
            reports.append([tag,expected,center,attack,round(prior,3),round(threshold,3)])
    with (out/'decoded-pivots.csv').open('w') as file:
        w=csv.writer(file)
        w.writerow(['voice','expected_seconds','expected_frame','envelope_crossing_ms','prior_rms_max_pcm','threshold_rms_pcm'])
        w.writerows(reports)
    with tempfile.TemporaryDirectory() as folder:
        bad=Path(folder)/'bad.txt'
        original=(ROOT/'input/chart.txt').read_text()
        for old,new in [('0+ 3. 9','0+ 24 9'),('0+ 3. 9','0+ 0 9'),('0+ 3. 9','0! 3. 9')]:
            bad.write_text(original.replace(old,new,1))
            try:
                read_score(bad)
            except ValueError:
                continue
            raise AssertionError('invalid score accepted')
    pages={}
    for path in sorted((ROOT/'scores').glob('*.pdf')):
        info=subprocess.check_output(['pdfinfo',str(path)],text=True)
        total=int(next(s for s in info.splitlines() if s.startswith('Pages:')).split()[1])
        assert total==(4 if path.name.startswith('00') else 3)
        contents=subprocess.check_output(['pdftotext','-layout',str(path),'-'],text=True)
        assert '500' in contents and '750' in contents and '48' in contents
        pages[path.name]=total
    assert len(pages)==4
    summary={'duration_seconds':120,'rate_hz':rate,'channels':2,'peak_pcm':actual_peak,'peak_dbfs':round(20*np.log10(actual_peak/32768),3),
             'decoded_pivot_hits':len(reports),'onset_latency_ms_range':[min(x[3] for x in reports),max(x[3] for x in reports)],
             'written_attacks':len(derived),'score_pages':pages,'master_sha256':hashlib.sha256((audio/'01-one-length.wav').read_bytes()).hexdigest()}
    (out/'verification.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
if __name__=='__main__':
    verify()
