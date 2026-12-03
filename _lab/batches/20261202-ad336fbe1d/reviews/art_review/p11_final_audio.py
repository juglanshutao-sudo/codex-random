"""Decode delivered listening windows against source WAVs and independent dry-stem excerpts."""
import hashlib
import json
from pathlib import Path
import subprocess
import wave
import numpy as np
h=Path(__file__).resolve().parent;p=h.parents[4]/'galley-harbor--ad33--p11'
def flac(path):
    return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',path,'-f','s16le','-c:a','pcm_s16le','pipe:1']),'<i2')
def wav(path):
    with wave.open(str(path)) as f:
        assert f.getframerate()==48000 and f.getsampwidth()==2
        return np.frombuffer(f.readframes(f.getnframes()),'<i2')
rows=[]
bulk={'one':wav(p/'audio/harbor.wav'),'two':wav(p/'audio/galley.wav'),'dry':flac(p/'audio/stems/shared.flac')}
levels=json.loads((p/'audio/windows/levels.json').read_text())
anchors=json.loads((p/'audio/anchors.json').read_text())
for anchor,clip in zip(anchors,levels):
    n=clip['number']; lo=clip['start_frame']; frames=clip['frames'];off=clip['anchor_offset']
    assert lo+off==anchor['start_frame'] and off==192000 and frames-off-anchor['sample_count']==192000
    source=wav(p/'audio/source'/(anchor['id']+'.wav'))
    assert np.array_equal(bulk['dry'][lo+off:lo+off+len(source)],source)
    row={'n':n,'start_frame':lo,'seconds':frames/48000,'dry_at_s':off/48000,'source_sha256':hashlib.sha256(source.tobytes()).hexdigest(),'max_pcm_errors':{}}
    for part in ['one','two','dry']:
        actual=flac(p/'audio/windows'/f'{n:02d}'/(part+'.flac'))
        exact=np.rint(bulk[part][lo:lo+frames].astype(float)*clip['parts'][part]['gain'])
        error=int(np.max(np.abs(exact-actual)))
        assert len(actual)==frames and error<=1
        row['max_pcm_errors'][part]=error
    rows.append(row)
print(json.dumps(rows,ensure_ascii=False,indent=2))
