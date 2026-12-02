"""Inspect the distributed alto exchange MP3 in sample space, independently of the mixer."""
import json
from pathlib import Path
import subprocess
import numpy as np

path = Path(__file__).resolve().parents[1]/'demo'/'alto-exchange.mp3'
raw = subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-f','f32le','-'])
x = np.frombuffer(raw,'<f4').reshape(-1,2).mean(axis=1)
rate, beat = 22050,15750  # 84 quarter notes per minute
assert len(x) == 48*beat
guided, opened = np.split(x,2)
delta = guided-opened
def rms(a):
    return float(np.sqrt(np.mean(a*a)))
def decibels(ratio):
    return round(float(20*np.log10(ratio)),2)

# Both halves contain the same accompaniment in bars 5 and 6.
context = slice(4*beat+3000,12*beat-3000)
residue = decibels(rms(delta[context])/rms(opened[context]))
assert residue < -35
# Some residual is expected from the lossy encoder. After subtracting passes the
# seven sung notes should remain. The common voices have not changed their gain.
rows=[]
for offset,length,note in [(0,1.5,62),(1.5,.5,64),(2,1,66),(3,1,69),
                            (4,2,67),(6,1,66),(7,1,62)]:
    a=round((16+offset)*beat)
    b=round(a+length*beat)
    window=delta[a+800:b-1900]
    mag=abs(np.fft.rfft(window*np.hanning(len(window)),n=131072))
    peak=np.argmax(mag)*rate/131072
    expected=440*2**((note-69)/12)
    error=round(float(1200*np.log2(peak/expected)),2)
    assert abs(error)<2
    rows.append({'sounding_midi':note,'peak_hz':round(float(peak),3),'error_cents':error})
report={'decoded_frames_per_channel':len(x),'seconds':round(len(x)/rate,6),
        'pass_start_s':[0,round(len(guided)/rate,6)],
        'alto_entry_s':[round(16*beat/rate,6),round((len(guided)+16*beat)/rate,6)],
        'bars_5_6_guided_minus_open_residual_db_relative_to_context':residue,
        'open_mix_rms_during_alto_phrase':round(rms(opened[16*beat:]),4),
        'seven_notes_recovered_by_subtracting_open_from_guided':rows}
print(json.dumps(report,indent=2))
