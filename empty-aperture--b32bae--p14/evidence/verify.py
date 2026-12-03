"""Reopen the exported album and run adversarial score, motor and alias checks."""
import argparse
import copy
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

import numpy as np
from scipy import integrate, signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rotor import RATE, TICKS, centres, decimate, mask_table, phase_at, pressure_at, validate
from aperture import compile_score, score_from


def rms(x):
    return float(np.sqrt(np.mean(x**2)))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audition(directory, score):
    rate, signal16 = wavfile.read(directory / 'triptych.wav')
    assert rate == RATE and signal16.dtype == np.int16 and signal16.shape[1] == 2
    x = signal16.astype(float) / 32768
    with (directory/'cues.tsv').open(encoding='utf-8') as f:
        cues = list(csv.reader(f, delimiter='\t'))[1:]
    results = []
    cursor = 0
    for cue, m in zip(cues,score['movements'], strict=True):
        a, b = map(int, cue[1:3])
        assert cursor == a
        cursor += round(rate * m['beats'] * 60 / m['bpm'])
        assert b == cursor
        stereo = x[a:b]
        peaks = np.max(np.abs(stereo),axis=0)
        levels = np.sqrt(np.mean(stereo**2,axis=0))
        assert np.all(peaks < .90) and np.all(levels > .02) and rms(stereo[:,0]-stereo[:,1]) > .005
        results.append(dict(title=m['title'],frames=b-a,seconds=(b-a)/rate,
                            rms_dbfs=(20*np.log10(levels)).round(3).tolist(),
                            peak_dbfs=(20*np.log10(peaks)).round(3).tolist()))
    assert cursor == len(x)
    # Last movement has a composed two-beat collective silence starting at beat 14.
    coda = int(cues[2][1])
    rest = x[coda+round((14*.75+.04)*rate):coda+16*3*rate//4]
    assert np.max(np.abs(rest)) == 0
    return dict(rate=rate,channels=2,frames=len(x),rest_confirmed_seconds=len(rest)/rate,
                movements=results,sha256=digest(directory/'triptych.wav'))


def periods(directory):
    with (directory/'key.tsv').open(encoding='utf-8') as f:
        key = list(csv.reader(f, delimiter='\t'))[1:]
    with (directory/'listener.tsv').open(encoding='utf-8') as f:
        card = list(csv.reader(f, delimiter='\t'))[1:]
    assert all(r[3:] == ['',''] for r in card)
    rate, encoded = wavfile.read(directory/'blind.wav')
    assert rate == RATE and encoded.ndim == 1 and len(encoded) == len(key)*rate*2
    stats = {}
    traces = {}
    for i, (row, listener) in enumerate(zip(key,card,strict=True)):
        rid = row[1]
        assert listener[0] == row[0] and rid not in ''.join(listener)
        src = encoded[i*2*rate+rate//4:i*2*rate+rate*5//4].astype(float)/32768
        # 144 kHz makes every half-degree tick exactly 20 samples at 10 rps.
        fine = signal.resample_poly(src,3,1,window=('kaiser',9))
        anchor = 3*rate//10
        span = 3*rate//10
        head = fine[anchor:anchor+span]
        errors = []
        for shift in range(1,TICKS+1):
            offset = 20 * shift
            other = fine[anchor+offset:anchor+offset+span]
            errors.append(rms(head-other)/rms(head))
        first = next(j+1 for j, error in enumerate(errors) if error < 0.001)
        strongest = int(np.argmax(np.abs(np.fft.rfft(src-src.mean()))[1:])+1)
        assert first == int(row[3]) and strongest == int(row[6])
        stats[rid] = dict(clip=row[0],first_repeat_ticks=first,first_repeat_ms=100*first/TICKS,
                          strongest_fft_hz=strongest,relative_error_12_5ms=errors[89],
                          relative_error_100ms=errors[-1],rms_dbfs=20*np.log10(rms(src)))
        traces[rid] = src
    assert [stats[k]['strongest_fft_hz'] for k in ('home','fifth','fold','slip')] == [240,360,560,560]
    assert stats['fold']['relative_error_12_5ms'] < .001
    assert stats['slip']['relative_error_12_5ms'] > .02 and stats['slip']['relative_error_100ms'] < .001
    return stats,traces


def aliasing():
    ring = dict(id='stress',groups=36,offsets=[0],width=1)
    lookup = mask_table(ring)
    waves = []
    for factor in (1,4,32):
        t = np.arange(RATE*factor//2)/(RATE*factor)
        waves.append(decimate(pressure_at(23.317*t,lookup), factor)[64:-64])
    direct, production, reference = waves
    raw_error = rms(direct-reference)
    filtered_error = rms(production-reference)
    gain = 20*np.log10(raw_error/filtered_error)
    assert gain >= 6
    return dict(width_ticks=1,rps=23.317,reference_oversampling=32,direct_rms_error=raw_error,
                production_rms_error=filtered_error,improvement_db=gain)


def motor():
    t = np.arange(4*48000+1)/48000
    knots = [(0,3.75),(1.25,17.25),(2,6),(3.125,21.5),(4,8)]
    v = np.interp(t,*np.asarray(knots).T)
    numerical = integrate.cumulative_trapezoid(v,t,initial=0)
    error = float(np.max(np.abs(phase_at(t,knots)-numerical)))
    assert error < 1e-8
    return dict(seconds=4,max_phase_error_turns=error,final_turns=float(numerical[-1]))


def recovery(directory, score):
    reasons = []
    edits = [
        lambda s: s['rings'][0].update(offsets=[0,2]),
        lambda s: s['movements'][0]['gates'].append(s['movements'][0]['gates'][0]),
        lambda s: s['movements'][0]['gates'].append([15.8,1,'home',.8,'hold']),
        lambda s: s['movements'][1]['motor'][0].__setitem__(1,11),
        lambda s: s['rings'][0].update(width=float('nan')),
        lambda s: s['rings'][0].update(move=[[12,0,1]]),
    ]
    for edit in edits:
        bad = copy.deepcopy(score)
        edit(bad)
        try:
            validate(bad)
        except ValueError as e:
            reasons.append(str(e))
        else:
            raise AssertionError('invalid score accepted')
    with tempfile.TemporaryDirectory() as scratch:
        temp=Path(scratch)
        source=temp/'edit.json'
        out=temp/'edition'
        bad = copy.deepcopy(score)
        bad['rings'][0]['offsets'] = [0,0]
        source.write_text(json.dumps(bad),encoding='utf-8')
        command = [sys.executable,str(ROOT/'aperture.py'),'render',str(source),str(out)]
        fail = subprocess.run(command,capture_output=True,text=True)
        assert fail.returncode == 2 and '交叠孔' in fail.stderr and not out.exists()
        # Recover under the same output path using the exported native score.
        compile_score(directory/'score.json',out,41)
        hashes = {p.name:digest(p) for p in out.iterdir()}
        assert hashes == {p.name:digest(p) for p in directory.iterdir()}
        edited = copy.deepcopy(score)
        for ring in edited['rings']:
            if ring['id'] == 'home':
                ring.update(groups=8,offsets=[0,26,52])
            if ring['id'] == 'fifth':
                ring['width'] = 5
        first_reply = next(g for g in edited['movements'][0]['gates'] if g[2] == 'home')
        first_reply[1] = 0.85
        source.write_text(json.dumps(edited,ensure_ascii=False),encoding='utf-8')
        alt = temp/'alternate'
        subprocess.run([sys.executable,str(ROOT/'aperture.py'),'render',str(source),str(alt)],
                       capture_output=True,text=True,check=True)
        with (alt/'key.tsv').open(encoding='utf-8') as f:
            shifted = next(r for r in csv.reader(f,delimiter='\t') if r[1] == 'home')
        assert shifted[2:4] == ['24','90'] and int(shifted[6]) == 560
        assert all(digest(out/file) != digest(alt/file) for file in ['triptych.wav','disc.svg','valves.svg'])
        amended = dict(ring='home',holes=int(shifted[2]),period_ticks=int(shifted[3]),
                       strongest_hz=int(shifted[6]),first_gate_beats=first_reply[1],
                       alternate_album_sha256=digest(alt/'triptych.wav'))
        (out/'listener.tsv').write_text('我的听记',encoding='utf-8')
        fail = subprocess.run([sys.executable,str(ROOT/'aperture.py'),'render',
                               str(directory/'score.json'),str(out)],capture_output=True,text=True)
        assert fail.returncode == 2 and (out/'listener.tsv').read_text(encoding='utf-8') == '我的听记'
        bad_command = [sys.executable,str(ROOT/'aperture.py'),'listen',str(out),'--movement','100']
        # FFplay is optional. Check the diagnostic without requiring an audio device.
        import shutil
        if shutil.which('ffplay'):
            invalid_play = subprocess.run(bad_command,capture_output=True,text=True)
            assert invalid_play.returncode == 2 and '超出范围' in invalid_play.stderr
    ns = {'s':'http://www.w3.org/2000/svg'}
    plate = ET.parse(directory/'disc.svg')
    holes = [p for p in plate.findall('.//s:path',ns) if ' A' in p.get('d','')]
    assert len(holes) == sum(len(centres(r)) for r in score['rings'])
    ET.parse(directory/'valves.svg')
    return dict(rejected=reasons,reopened_files_sha256=hashes,engraved_apertures=len(holes),
                failed_build_left_no_output=True,listener_notes_preserved=True,edited_edition=amended)


def chart(traces, path):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    fig, axes=plt.subplots(2,2,figsize=(9,5.7),layout='constrained')
    for row,(rid,label,color) in enumerate([('fold','Eight triplets','#784a64'),('slip','One hole shifted','#526a69')]):
        x=traces[rid]
        # Rotate the displayed trace to place the shifted aperture inside this window.
        start=round(.042*RATE)
        size=round(.030*RATE)
        t=np.arange(size)*1000/RATE
        y=x[start:start+size]; shifted=x[start+600:start+600+size]
        a=axes[row,0]
        a.plot(t,y,color=color,lw=1.4,label='original')
        a.plot(t,shifted,color='#b05635',lw=1,ls='--',label='shifted by 12.5 ms')
        a.set(title=label,xlabel='Time (ms)',ylabel='PCM amplitude',xlim=(0,30))
        if row==0:
            a.legend(loc='upper right',fontsize=8)
        b=axes[row,1]
        amp=abs(np.fft.rfft(x-x.mean()))
        bins=np.arange(1,1201,1)
        b.plot(bins,20*np.log10(np.maximum(amp[bins]/amp.max(),1e-6)),color=color,lw=.85)
        b.set(title='Steady-state spectrum',xlabel='Frequency (Hz)',ylabel='dB re. peak',ylim=(-75,5),xlim=(0,1200))
        b.annotate('560 Hz',xy=(560,0),xytext=(680,-12),arrowprops={'arrowstyle':'->'},fontsize=9)
    fig.savefig(path,dpi=130)
    plt.close(fig)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--report',type=Path)
    parser.add_argument('--chart',type=Path)
    args=parser.parse_args()
    directory=ROOT/'demo'
    score=score_from(directory/'score.json')
    stats,traces=periods(directory)
    result=dict(album=audition(directory,score),listening=stats,motor=motor(),aliasing=aliasing(),
                recovery=recovery(directory,score))
    payload=json.dumps(result,indent=2,ensure_ascii=False)+'\n'
    if args.report:
        args.report.write_text(payload,encoding='utf-8')
    if args.chart:
        chart(traces,args.chart)
    print(payload)
