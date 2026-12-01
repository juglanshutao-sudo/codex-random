"""Audit the shipped Second Light movies and recordings after codec decoding."""
import json
from pathlib import Path
import subprocess
import numpy as np

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'sample/second-light.mp4'
EDITION=ROOT/'edition/described.mp4'
RUN=['ffmpeg','-v','error','-threads','1','-filter_threads','1','-i']


def sound(p):
    raw=subprocess.check_output([*RUN,str(p),'-map','0:a:0','-ar','48000','-ac','2','-f','f32le','-'])
    return np.frombuffer(raw,'<f4').reshape(-1,2)


def picture(p):
    raw=subprocess.check_output([*RUN,str(p),'-map','0:v:0','-vf','scale=80:45',
                                 '-pix_fmt','gray','-threads','1','-f','rawvideo','-'])
    return np.frombuffer(raw,'u1').reshape(-1,45,80).astype('i2')


def corr(a,b):
    return round(float(np.corrcoef(a,b)[0,1]),6)


def check():
    ledger=json.loads((ROOT/'edition/timing.json').read_text())
    src=picture(SOURCE);out=picture(EDITION)
    # Anchor and hold durations independently inferred from the sheet and each WAV's sample count.
    rate,fps=48000,24
    s=2000
    lengths=[len(sound(ROOT/'sample'/f'{name}.wav')) for name in ['title','beam','reply','depart']]
    extra_beam=(lengths[1]+s-1)//s-(258-212)
    extra_reply=(lengths[2]+s-1)//s
    n=extra_beam+extra_reply
    expected=np.r_[np.arange(258),np.full(n,257),np.arange(258,528)]
    assert len(out)==len(expected)==ledger['output_frames'] and len(src)==528
    mae=np.abs(out-src[expected]).mean(axis=(1,2))
    assert max(mae)<1
    a,b=sound(SOURCE),sound(EDITION)
    # A bell precedes the edits. The radio reply follows both.
    protected={}
    for name,start,end,offset in [('bell',6,7.75,0),('radio',13,14.67,n*s)]:
        x,y=round(start*rate),round(end*rate)
        protected[name]=[corr(a[x:y,ch],b[x+offset:y+offset,ch]) for ch in (0,1)]
        assert min(protected[name])>.985
    voices={}
    for cue,start in zip(['title','beam','reply','depart'],[0,212,258+extra_beam,394+n]):
        voice=sound(ROOT/'sample'/f'{cue}.wav')[:,0]
        cut=b[start*s:start*s+len(voice),0]
        value=corr(voice,cut)
        assert value>.96
        voices[cue]=dict(decoded_correlation=value, rms_dbfs=round(float(20*np.log10(np.sqrt(np.mean(cut**2)))),2))
    stream=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(EDITION)]))['streams']
    embedded=subprocess.check_output([*RUN,str(EDITION),'-map','0:s:0','-f','webvtt','-'],text=True)
    assert '00:16.792 --> 00:17.659' in embedded and '[Boat radio] We see you.' in embedded
    assert embedded.count('-->')==6
    return dict(source_frames=len(src),decoded_frames=len(out),freeze_frame_source=257,
                hold_lengths_frames=[extra_beam,extra_reply],max_frame_mean_absolute_gray_error=round(float(max(mae)),4),
                protected_left_right_correlations=protected,description_voice_fingerprints=voices,
                embedded_caption_events=6,embedded_radio_ms=[16792,17659],decoded_audio_peak=float(np.max(np.abs(b))),
                output_tracks=[dict(codec=s['codec_name'],duration=s.get('duration')) for s in stream])


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
