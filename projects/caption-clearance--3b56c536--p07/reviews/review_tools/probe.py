"""From the archived P07 project root. CLI and native Chromium via embedded local video."""
import json, subprocess, sys, shlex, tempfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
from probe_native import measure, film
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    # Word-separated wide technical labels. 39 characters, below the 40-cell heuristic.
    line=' '.join(['WWWWWWWWW']*4)
    text='WEBVTT\n\nwide\n00:00.000 --> 00:02.000\n'+line+'\n\nslide\n00:02.000 --> 00:04.000\n<v Host>Leave it here.\n'
    marks={'regions':[{'label':'meter readout','start_ms':0,'end_ms':2000,'rect':[0.2,.859,.8,.90]},
                      {'label':'full-frame diagram','start_ms':2000,'end_ms':4000,'rect':[0,0,1,1]}]}
    vtt=root/'input.vtt'; vtt.write_text(text)
    track=root/'regions.json'; track.write_text(json.dumps(marks))
    out=root/'out'
    def run(out):
        a=[sys.executable,'-B','clearance.py',str(vtt),str(track),'--out',str(out),'--fail-on-review']
        p=subprocess.run(a,capture_output=True,text=True)
        print('$',shlex.join(a),'\n',p.returncode,p.stdout,p.stderr)
        return p.returncode
    assert run(out)==3
    planned=(out/'captions.vtt').read_text()
    print(planned)
    r=json.loads((out/'report.json').read_text())
    print('wide',r['cues'][0],'slide',r['cues'][1])
    assert '<v Host>Leave it here.' in planned and line in planned
    assert 'full-frame diagram 2000–4000 ms' in (out/'preview.txt').read_text()
    film(root/'meter.webm',4,"drawbox=x=128:y=309:w=384:h=15:color=red:t=fill:enable='lt(t,2)'")
    observed=measure(planned,root/'meter.webm',[1,3],root/'capture')
    print(json.dumps(observed))
    import shutil
    shutil.copy(root/'capture/native-01.png',Path(__file__).parent/'fresh-wide.png')
    from PIL import Image
    lo=observed['results'][0]['painted_bbox_px']
    print('observed overlap in obstacle=',lo[0]<512 and lo[2]>128 and lo[1]<324 and lo[3]>309)
    track.write_text('{"regions":[{"label":"bad","start_ms":0,"end_ms":100,"rect":[0,1,1,0]}]}')
    assert run(root/'bad')==2 and not (root/'bad').exists()
