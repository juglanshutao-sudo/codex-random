"""Sample-aligned comparison of Cueweave exports. Never resample either take."""
from array import array
from collections import defaultdict
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import wave
from synth import frame, RATE


def side(take):
    path=take.path/'preview.wav'
    with wave.open(str(path)) as stream:
        samples=array('h',stream.readframes(stream.getnframes()))
    if sys.byteorder!='little':
        samples.byteswap()
    labels=defaultdict(list)
    for event in take.decisions['log']:
        if event['kind'] in ('lock','enter'):
            t=F(event['at'])
            labels[frame(t,take.score['bpm'])].append(dict(beat=str(t),kind=event['kind'],
                       section=event.get('section',event.get('target')),request=event['request']))
    return samples, labels, dict(title=take.score['title'],bpm=take.score['bpm'],
                                 frames=len(samples),gain=take.audio['gain'],
                                 wav_sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def notes_at(take, position):
    return [{k:v for k,v in note.items() if k in ('section','role','note','cycle','request','voice','pitch','level','at','end')}
            for note in take.notes if int(note['first_frame'])<=position<int(note['stop_frame'])]


def compare(left, right, dest):
    if dest.exists():
        raise ValueError(f'output exists: {dest}; choose a new directory')
    a, a_marks, a_meta=side(left)
    b, b_marks, b_meta=side(right)
    shared=min(len(a),len(b))
    total=max(len(a),len(b))
    bounds=sorted({0,len(a),len(b),*a_marks,*b_marks})
    windows=[]
    witness=None
    changes=0
    for start,stop in zip(bounds,bounds[1:]):
        row=dict(start_frame=start,stop_frame=stop,left_marks=a_marks[start],right_marks=b_marks[start])
        first=last=None
        number=peak=0
        for i in range(start,min(stop,shared)):
            delta=abs(a[i]-b[i])
            if delta:
                if first is None:
                    first=i
                last=i
                number+=1
                peak=max(peak,delta)
        changes+=number
        row.update(shared_changed_frames=number,first_changed=first,last_changed=last,peak_difference=peak,
                   present='both' if start<shared else ('left' if start<len(a) else 'right'))
        if witness is None and first is not None:
            witness=dict(frame=first,seconds=str(F(first,RATE)),left_sample=a[first],right_sample=b[first],
                         left_notes=notes_at(left,first),right_notes=notes_at(right,first))
        windows.append(row)
    report=dict(sample_rate=RATE,left=a_meta,right=b_meta,common_prefix_frames=shared if witness is None else witness['frame'],
                shared_changed_frames=changes,left_only_frames=len(a)-shared,right_only_frames=len(b)-shared,
                first_pcm_change=witness,windows=windows)
    # Preserve PCM levels independently. Missing tail receives silence only in the listening copy.
    stereo=array('h',[0])*(2*total)
    stereo[:2*len(a):2]=a
    stereo[1:2*len(b):2]=b
    if sys.byteorder!='little':
        stereo.byteswap()
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        package=Path(tmp)/'pair'
        package.mkdir()
        with wave.open(str(package/'audition.wav'),'wb') as stream:
            stream.setparams((2,2,RATE,total,'NONE','not compressed'))
            stream.writeframes(stereo.tobytes())
        (package/'alignment.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        package.rename(dest)
    return report
