"""Independent check. Arguments: project_directory rebuilt_stems playback_capture_directory."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from scipy.io import wavfile
from scipy.signal import correlate
import numpy as np

project, stems, captures = map(Path, sys.argv[1:4])
fs = 48000
def wav(name):
    rate, arr = wavfile.read(stems / f'{name}.wav')
    assert rate == fs
    return arr.astype(float) / 32767

def pitch(name):
    offsets = {'C':-9,'D':-7,'E':-5,'F':-4,'G':-2,'A':0,'B':2}
    return 440 * 2**((offsets[name[0]] + 12*(int(name[-1])-4))/12)

def db(amplitude):
    return 20*np.log10(max(1.e-15, float(amplitude)))

def peak(wave, lo, hi):
    nfft=262144
    spec=np.abs(np.fft.rfft(wave*np.hanning(len(wave)), n=nfft))
    left=int(lo*nfft/fs)
    h=left+np.argmax(spec[left:int(hi*nfft/fs)+1])
    a,b,c=np.log(spec[h-1:h+2])
    return (h + .5*(a-c)/(a-2*b+c))*fs/nfft

def project_at(wave, frequency):
    w=np.hanning(len(wave))
    return abs(np.sum(w*wave*np.exp(-2j*np.pi*frequency*np.arange(len(wave))/fs)))*2/sum(w)

x,y,prod,diff,master=(wav(k) for k in ('x','y','product','difference','master'))
hashes = json.loads((project/'evidence/pcm-sha256.json').read_text())
assert all(hashlib.sha256((stems/k).read_bytes()).hexdigest()==v for k,v in hashes.items())
base = 0
rows=[]
for mov in json.loads((project/'score.json').read_text())['movements']:
    beats = 0.
    for phrase in mov['phrases']:
        for low, length in zip(phrase['low'].split(), map(float,phrase['beats'].split()), strict=True):
            start = base + round(fs*beats*60/mov['bpm'])
            beats += length
            end = base + round(fs*beats*60/mov['bpm'])
            a,b=start+round(.43*(end-start)),start+round(.70*(end-start))
            cut=slice(a,b)
            xf,yf=(peak(v[cut],320,950) for v in (x,y))
            lower,upper=peak(prod[cut],100,295),peak(prod[cut],800,1750)
            rows.append((phrase['name'],start,low,length,lower,upper,abs(lower-pitch(low)),abs(upper-xf-yf),
                        db(project_at(prod[cut],lower))-db(project_at(x[cut]+y[cut],lower))))
    base = end + round(fs*mov['gap'])
assert base==len(master)
summary={}
for phrase in ['水线显影','倒流','底栖','落底']:
    ns=[r for r in rows if r[0]==phrase]
    summary[phrase]={'start_s':round(ns[0][1]/fs,4),'observed_lower_hz':[round(r[4],3) for r in ns]}
coda=next(r[1] for r in rows if r[0]=='底栖')
residual=np.max(np.abs(master[coda:]-.85*1.26*diff[coda:,None]),axis=1)
out = {'notes':len(rows),'total_frames':base,'motives':summary,
       'max_abs_diff_pitch_error_hz':max(r[6] for r in rows),
       'max_abs_sum_pitch_error_hz':max(r[7] for r in rows),
       'weakest_product_minus_linear_difference_db':min(r[8] for r in rows),
       'max_error_product':float(np.max(abs(x*y-prod))),
       'zero_one_source_max':float(np.max(abs(x*0*y))),
       'coda_max_flattened_residual':max(residual),
       'coda_first_sample_after_last_excess':coda+int(np.flatnonzero(residual>.00004)[-1])+1 if np.any(residual>.00004) else coda,
       'ffplay':{}}
decoded = np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(project/'release/concert.m4a'),
                         '-map','0:a:0','-f','f32le','-']),dtype='<f4').reshape(-1,2)
for channels,name in [(2,'stereo'),(1,'mono')]:
    capture=np.fromfile(captures/(name+'.pcm'),dtype='<i2').reshape(-1,channels).astype(float)/32768
    ref=decoded if channels==2 else np.mean(decoded,axis=1,keepdims=True)
    offset=int(np.argmax(correlate(capture[:155000,0],ref[:144000,0],mode='valid',method='fft')))
    portion=capture[offset:offset+len(ref)]
    n=len(portion)
    correlation=np.sum(portion*ref[:n],dtype=float)/np.sqrt(np.sum(portion**2)*np.sum(ref[:n].astype(float)**2))
    out['ffplay'][name]=dict(leading=offset,covered=n,required=len(ref),coherence=round(float(correlation),9))
print(json.dumps(out, ensure_ascii=False, indent=2))
