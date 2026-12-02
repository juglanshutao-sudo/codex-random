import json,sys,tempfile,subprocess,shlex
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path('tools').resolve()))
from probe_native import film,measure
evidence=Path(__file__).parent/'raster-ee2827f4'
evidence.mkdir(exist_ok=True)
def run(c):
    p=subprocess.run([sys.executable,'-B',*map(str,c)],capture_output=True,text=True)
    print('$',shlex.join(list(map(str,c))),'exit',p.returncode,p.stdout,p.stderr); assert p.returncode==0
def csvfmt(obj): return json.dumps(obj,ensure_ascii=False)
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp); vtt=root/'input.vtt'; regions=root/'regions.json'; movie=root/'quiet.webm'
    vtt.write_text('WEBVTT\n\ngauge\n00:00.000 --> 00:02.000\nWatch the instrument panel carefully and wait for the green indicator before releasing the pressure valve.\n\nwide\n00:02.000 --> 00:04.000\n'+' '.join(['WWWWWWWWW']*4)+'\n')
    film(movie,4);refs=[]
    for band in ('source','lower','upper'):
        track=vtt
        if band!='source':
            reg=[] if band=='lower' else [dict(label='panel',start_ms=0,end_ms=4000,rect=[0,.66,1,1])]
            regions.write_text(csvfmt(dict(regions=reg)))
            out=root/band
            run(['clearance.py',vtt,regions,'--out',out,'--fail-on-review'])
            track=out/'captions.vtt'
            report=json.loads((out/'report.json').read_text())
            assert [c['pose'] for c in report['cues']]==[band,band]
        result=measure(track.read_text(),movie,[1,3],evidence/band)
        print(result['renderer'],band)
        for i,s in enumerate(result['results']):
            box=s['painted_bbox_px']
            image=Image.open(evidence/band/s['screenshot']).convert('RGB').crop(box)
            raster=(image.size,image.tobytes())
            if band=='source': refs.append(raster)
            else: assert raster==refs[i]
            assert s['active_ids']==[['gauge'],['wide']][i]
            print(band,s['active_ids'],box,'source raster identical',raster==refs[i])
    for mode in ['approximate','native']:
        out=root/mode
        run(['clearance.py','evidence/v0/input.vtt','examples/margin.json','--out',out, *(['--native'] if mode=='native' else [])])
        report=json.loads((out/'report.json').read_text()); c=report['cues'][1]
        print(mode,report['review_count'],c['status'],csvfmt(c['candidates']))
        assert c['status']==('locked' if mode=='native' else 'review')
        if mode=='native':
            measurement=json.loads((out/'native-profile.json').read_text())
            (evidence/'measured.json').write_text(json.dumps(measurement,indent=2))
            assert not c['candidates'][0]['conflicts']
