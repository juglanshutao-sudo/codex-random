"""Build and decode two frame-labelled test editions with independent clock witnesses."""
import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
N=90
RATE=48000
WIDTH,HEIGHT=192,80
FF=['ffmpeg','-loglevel','error','-threads','1','-filter_threads','1','-nostdin']
PULSES=[874,2405,4119]
ANCHORS=[0,1,1,*range(3,69,2)]


def wav(path, data):
    with wave.open(str(path),'wb') as stream:
        stream.setparams((1,2,RATE,0,'NONE','not compressed'))
        stream.writeframes(np.rint(np.asarray(data)*32767).astype('<i2').tobytes())


def movie_frames(fps):
    for i in range(N):
        im=Image.new('RGB',(WIDTH,HEIGHT),'#142c37')
        d=ImageDraw.Draw(im)
        d.text((6,5),'SOURCE %02d     %s fps'%(i,str(fps)),fill='#f5debc')
        d.rectangle((6,24,7+i*2,30),fill='#e38559')
        for bit in range(7):
            x=5+bit*26
            d.rectangle((x,46,x+20,70),fill='white' if i&(1<<bit) else 'black')
        yield im.tobytes()


def stamp(ms):
    return f'00:00:{ms//1000:02}.{ms%1000:03}'


def trial(fps, out):
    with tempfile.TemporaryDirectory(prefix='margin-choir-rational-') as temp:
        w=Path(temp)
        def sample(f):
            return round(f*RATE/fps)
        # A changing, continuous source-frequency pilot distinguishes even a single sample of clock offset.
        t=np.arange(sample(N))/RATE
        pilot=.26*np.sin(2*np.pi*(530*t+31*t*t))+.15*np.sin(2*np.pi*(1429*t+19*t*t))
        wav(w/'pilot.wav',pilot)
        waveforms=[]
        for i,length in enumerate(PULSES):
            x=np.arange(length)/RATE
            pulse=.62*np.sin(2*np.pi*(401+68*i)*x)*np.minimum(1,np.arange(length)/64)*np.minimum(1,np.arange(length)[::-1]/64)
            waveforms.append(pulse)
            wav(w/f'p{i}.wav',pulse)
        subprocess.run([*FF,'-f','rawvideo','-pix_fmt','rgb24','-s',f'{WIDTH}x{HEIGHT}','-r',str(fps),
                        '-i','pipe:0','-i',str(w/'pilot.wav'),'-c:v','libx264','-crf','10','-pix_fmt','yuv420p',
                        '-video_track_timescale',str(fps.numerator),'-c:a','pcm_s16le',str(w/'source.mov')],
                       input=b''.join(movie_frames(fps)),check=True)
        caption_ms=[round(f*1000/fps) for f in [78,84]]
        (w/'source.vtt').write_text(f'WEBVTT\n\n{stamp(caption_ms[0])} --> {stamp(caption_ms[1])}\nPilot continues.\n')
        cues=[dict(id=f'pulse-{i}',start_frame=a,end_frame=a,mode='extend',clip=f'p{i%3}.wav',text=f'Pulse {i+1}.')
              for i,a in enumerate(ANCHORS)]
        (w/'sheet.json').write_text(json.dumps(dict(schema=1,language='eng',video='source.mov',
                                                    captions='source.vtt',protected=[[72,90]],cues=cues)))
        subprocess.run([sys.executable,str(HERE/'choir.py'),'render',str(w/'sheet.json'),'--out',str(w/'edition')],check=True)
        ed=w/'edition/described.mp4'
        plan=json.loads((w/'edition/timing.json').read_text())
        # Compute each minimum integer-frame hold by counting until the absolute sample span fits the voice.
        inserted=0
        holds=Counter()
        ideal_positions=[]
        rounded_edits=0
        for i,a in enumerate(ANCHORS):
            voice=PULSES[i%3]
            start=a+inserted; slots=0
            while sample(start+slots)-sample(start) < voice:
                slots+=1
            assert plan['cues'][i]['output_start_sample']==sample(start)
            assert plan['cues'][i]['hold_frames']==slots
            rounded_edits+=sample(slots)
            ideal_positions.append(sample(start))
            holds[a]+=slots;inserted+=slots
        expected=[]
        for i in range(N):
            expected.extend([max(0,i-1)]*holds[i])
            expected.append(i)
        raw=subprocess.check_output([*FF,'-i',str(ed),'-map','0:v:0','-pix_fmt','gray','-f','rawvideo','-'])
        pictures=np.frombuffer(raw,'u1').reshape(-1,HEIGHT,WIDTH)
        labels=np.sum((pictures[:,58,15:172:26]>128).astype('i2')*(2**np.arange(7)),axis=1).tolist()
        assert labels==expected
        raw=subprocess.check_output([*FF,'-i',str(ed),'-map','0:a:0','-f','f32le','-ar','48000','-ac','1','-'])
        actual=np.frombuffer(raw,'<f4')
        voice_matches=[]
        for i,o in enumerate(ideal_positions):
            pulse=waveforms[i%3]
            voice_matches.append(float(np.corrcoef(pulse,actual[o:o+len(pulse)])[0,1]))
        assert min(voice_matches)>.97
        # Measure phase alignment in the middle of the first resumed source frame at every unique edit.
        matches=[]
        for a in sorted(holds):
            source_start=sample(a)+250
            output_start=sample(a+sum(v for k,v in holds.items() if k<=a))+250
            x=pilot[source_start:source_start+900]
            ranked=[(float(np.corrcoef(x,actual[output_start+lag:output_start+lag+len(x)])[0,1]),lag)
                    for lag in range(-12,13)]
            matches.append(max(ranked))
        assert min(c for c,_ in matches)>.995 and max(abs(lag) for _,lag in matches)<=1
        extracted=subprocess.check_output([*FF,'-i',str(ed),'-map','0:s:0','-f','webvtt','-'],text=True)
        final_ms=[round(Fraction(ms)+1000*inserted/fps) for ms in caption_ms]
        timing=' --> '.join(stamp(ms)[3:] for ms in final_ms)
        assert extracted.count('-->')==len(cues)+1 and timing+'\nPilot continues.' in extracted
        # Decoded source pilot in the protected final region repeats after all holds.
        tail_src=sample(76);tail_out=sample(76+inserted)
        tail=float(np.corrcoef(pilot[tail_src:tail_src+6000],actual[tail_out:tail_out+6000])[0,1])
        assert tail>.995
        physical=out/f'clock-{fps.numerator}.mp4'
        physical.write_bytes(ed.read_bytes())
        return dict(rate=str(fps),source_frames=N,recordings=len(cues),distinct_hold_boundaries=len(holds),
                    inserted_frames=inserted,decoded_output_frames=len(pictures),incorrect_picture_labels=0,
                    exact_recording_start_samples_verified=len(ideal_positions),minimum_decoded_pulse_correlation=round(min(voice_matches),6),
                    naive_per_edit_rounding_error_samples=rounded_edits-sample(inserted),
                    naive_per_frame_rounding_error_samples=inserted*sample(1)-sample(inserted),
                    maximum_pilot_lag_samples=max(abs(k) for _,k in matches),
                    minimum_pilot_correlation=round(min(c for c,_ in matches),6),protected_tail_correlation=round(tail,6),
                    embedded_cue_count=extracted.count('-->'),final_caption_ms=final_ms,
                    physical_check_clip=physical.name)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True,help='new directory for proof clips and results')
    a=p.parse_args()
    if a.out.exists():
        p.error('use a new output directory')
    a.out.mkdir(parents=True)
    results=[trial(Fraction(n,1001),a.out) for n in (24000,30000)]
    report=json.dumps(results,indent=2)+'\n'
    (a.out/'results.json').write_text(report)
    print(report)
