"""Independent asset audit with no production imports or helpers."""
import hashlib, json, subprocess, sys, wave
from pathlib import Path
import numpy as np
root=Path(sys.argv[1])/'audio'
def decode(f):
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=channels,sample_rate','-of','json',f]))['streams'][0]
    assert meta['channels']==1 and meta['sample_rate']=='48000',meta
    return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',f,'-f','s16le','-']),'<i2').astype('int32')
keys=['harbor','galley'];full=[decode(root/(k+'.wav')) for k in keys]
shared=decode(root/'stems/shared.flac')
diff=[int(np.abs(f-decode(root/'stems'/(k+'-context.flac'))-shared).max()) for k,f in zip(keys,full)]
assert diff==[0,0]
rows=json.loads((root/'windows/levels.json').read_text());anchors=json.loads((root/'anchors.json').read_text())
checks=[];assert len(rows)==len(anchors)==6
for a,r in zip(anchors,rows):
    source=decode(root/'source'/(a['id']+'.wav'))
    assert hashlib.sha256(source.astype('<i2').tobytes()).hexdigest()==a['pcm_sha256']
    pos=round(a['at']*48000)
    assert pos==a['start_frame'] and np.array_equal(source,shared[pos:pos+len(source)])
    start=r['start_frame'];n=r['frames']
    assert pos-start==4*48000 and r['anchor_offset']==pos-start
    dry=np.zeros(n,dtype='int32');dry[pos-start:pos-start+len(source)]=source
    values={}
    for label,sig in zip(('one','two','dry'),[full[0][start:start+n],full[1][start:start+n],dry]):
        f=root/'windows'/f'{r["number"]:02d}'/(label+'.flac')
        decoded=decode(f);assert len(decoded)==n
        delta=int(np.abs(np.rint(sig*r['parts'][label]['gain'])-decoded).max());assert delta<=1
        values[label]=dict(frames=n,max_pcm_delta=delta,asset_sha256=hashlib.sha256(f.read_bytes()).hexdigest())
    checks.append(dict(cue=r['number'],anchor_frame=pos,offset=pos-start,source_pcm_sha256=a['pcm_sha256'],tracks=values))
print(json.dumps(dict(session='TECH_ONLY',rate=48000,stem_subtraction_max_delta=diff,cues=checks),indent=2))
