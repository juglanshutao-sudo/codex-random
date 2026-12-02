"""Offline mechanism and release checks. Uses manufactured plates and real PNGs."""
import hashlib
import json
import tempfile
import wave
from pathlib import Path
from PIL import Image
import numpy as np
from session_render import render
from src.reader import read_plate, scan, edit
from src.score import NAMES, RATE, WIDTH, SECONDS

ROOT=Path(__file__).resolve().parent
def rms(x):return float(np.sqrt(np.mean(np.square(x.astype(float)))))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def tone(clip):return round(np.argmax(abs(np.fft.rfft(clip*np.hanning(len(clip)))))*RATE/len(clip),2)

def run(tmp):
    q=tmp/'probe.png'
    def fixture(rows):
        Image.fromarray(np.repeat(rows.astype('uint8')[:,None],WIDTH,axis=1)).save(q)
    fixture(np.full(RATE,127));assert not np.any(scan([q]))
    print('Constant exposure at 127/255: silence, peak 0.')
    y=np.arange(RATE);fixture((y%32<16)*255)
    measured=tone(scan([q]))
    assert measured==250;print('Black/white period 32 rows, decoded dominant frequency',measured,'Hz.')
    fixture((y%8<4)*255)
    narrow,wide=[rms(scan([q],slit)[240:-240]) for slit in (1,9)]
    assert wide/narrow < .3
    print(f'1000 Hz bars, slit 1→9 rows: {narrow:.2f} → {wide:.2f} PCM RMS (ratio {wide/narrow:.4f}).')
    pulse=np.zeros(RATE);pulse[4000]=255;fixture(pulse);imp=scan([q],5)
    expected=round((1/5-1/401)*1.8*32767)
    assert np.all(abs(imp[3998:4003].astype(int)-expected)<=1)
    assert np.count_nonzero(imp>0)==5
    print('Single bright row: five positive samples for a five-row slit, center',int(imp[4000]),'expected',expected)
    paths=[ROOT/'release'/'plates'/(name+'.png') for name in NAMES]
    with wave.open(str(ROOT/'release'/'slit-orchestra.wav')) as w:
        assert (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())==(1,2,RATE,36*RATE)
        pcm=np.frombuffer(w.readframes(w.getnframes()),'<i2')
    assert np.array_equal(scan(paths),pcm)
    for i,p in enumerate(paths):
        assert read_plate(p).shape==(RATE,1152)
        a=pcm[i*12*RATE:(i+1)*12*RATE]
        power=abs(np.fft.rfft(a))**2
        f99=np.searchsorted(np.cumsum(power),.99*sum(power))/(len(a)/RATE)
        print(f'{p.name}: 1152×8000, {len(a)} samples, peak {np.max(abs(a))}, RMS {rms(a):.1f}, 99% energy below {f99:.1f} Hz')
        assert 100<rms(a) and max(abs(a))<32767
    print('36.000 s PCM reconstructed byte for byte from three released plates.')
    origin=digest(paths[0]); start,end=4.04,4.74
    for op in ('mute','comb','widen'):
        out=tmp/(op+'.png')
        edit(paths[0],out,start,end,op)
        a,b=round(start*RATE),round(end*RATE)
        delta=scan([out,*paths[1:]]).astype(int)-pcm.astype(int)
        assert np.any(delta[a:b]) and not np.any(delta[:a-201]) and not np.any(delta[b+201:])
        inside=scan([out])[a+201:b-201]
        if op=='mute':assert not np.any(inside)
        if op=='comb':assert abs(tone(inside)-250)<1
        print(f'{op} [4.04, 4.74): interior RMS {rms(inside):.1f}; changed {np.count_nonzero(delta)} samples; outside ±201 rows delta 0.')
    try:edit(paths[0],paths[0],0,1,'mute')
    except ValueError:pass
    else:raise AssertionError('input overwrite accepted')
    assert digest(paths[0])==origin
    try:scan(paths,2)
    except ValueError:pass
    else:raise AssertionError('even slit accepted')
    Image.new('L',(96,80)).save(q)
    try:read_plate(q)
    except ValueError:pass
    else:raise AssertionError('wrong geometry accepted')
    print('Rejected input overwrite, even slit and wrong geometry. Original plate SHA-256 unchanged.')
    session=ROOT/'release'/'second-pass.slit.json'
    output=tmp/'edition'
    count,total=render(session,paths[0].parent,output)
    assert (count,total)==(3,288000)
    with wave.open(str(output/'edited.wav')) as audio:
        altered=np.frombuffer(audio.readframes(total),'<i2')
    assert np.array_equal(altered,scan(sorted((output/'plates').glob('*.png'))))
    assert not np.array_equal(altered,pcm)
    print(f'Example session: three cuts, 288000 decoded samples, WAV SHA-256 {digest(output/"edited.wav")}.')
    for error in ('source hash','final cut'):
        recipe=json.loads(session.read_text())
        if error=='source hash':recipe['sources'][0]='wrong'
        else:recipe['cuts'][-1]['to']=3*RATE*SECONDS
        bad=tmp/'invalid.json'
        bad.write_text(json.dumps(recipe))
        try:render(bad,paths[0].parent,tmp/'partial-edition')
        except ValueError:pass
        else:raise AssertionError(f'invalid {error} accepted')
        assert not (tmp/'partial-edition').exists()
        print(f'Invalid {error}: rejected; no output directory created.')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as directory:run(Path(directory))
