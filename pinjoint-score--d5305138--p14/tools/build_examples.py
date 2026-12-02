"""Rebuild all original shorts, their real media, and independent pose audits."""
from pathlib import Path
import argparse
import json
import subprocess
import sys
from PIL import Image, ImageSequence
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pinjoint.templates import make_template
from pinjoint.score import save,set_key
from pinjoint.export import export_score
from pinjoint.engine import sample
from pinjoint.audit import audit
from pinjoint.render import build_scene

ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser();p.add_argument('--formats',default='svg,gif,mp4,sheet');args=p.parse_args()
    results={}
    for name in ('wave','bow','step'):
        score=make_template(name)
        save(score,ROOT/'examples'/f'{name}.json',overwrite=True)
        out=ROOT/'outputs'/name
        manifest=export_score(score,out,formats=args.formats.split(','),overwrite=out.exists())
        results[name]={'frames':manifest['frame_count'],'audit':json.loads((out/'audit.json').read_text()),'video':json.loads((out/'video-probe.json').read_text()) if (out/'video-probe.json').exists() else None}
        if (out/'animation.mp4').exists():
            dest=ROOT/'evidence'/f'{name}-decoded.png'
            subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(score['duration']/2),'-i',str(out/'animation.mp4'),'-frames:v','1',str(dest)],check=True)
        if (out/"animation.gif").exists():
            with Image.open(out/"animation.gif") as im:
                durations=[f.info.get("duration",0) for f in ImageSequence.Iterator(im)]
                results[name]["gif"]={"frames":len(durations),"duration_ms":sum(durations),"size":im.size}
                im.seek(len(durations)//2)
                im.convert("RGB").save(ROOT/"evidence"/f"{name}-gif-decoded.png")
        print(name,manifest['frame_count'],'frames',results[name]['audit']['passed'],flush=True)
    # A deliberately unreachable goal is a real diagnostic example, not a curated short.
    bad=set_key(make_template('wave'),'right_arm',2.4,[3.8,3.0])
    bad['title']='Constraint study / the unreachable invitation'
    save(bad,ROOT/'examples'/'unreachable.json',overwrite=True)
    frames=sample(bad)
    selected=min(frames,key=lambda f:abs(f['time']-2.4))
    build_scene(bad,selected,diagnostic=True).png(scale=2).save(ROOT/'evidence'/'unreachable-diagnostic.png')
    results['unreachable']={'audit':audit(bad,frames),'peak_residual':max(c['residual'] for f in frames for c in f['chains'].values()),'expected':'target residual remains visible; lengths, angles and contacts stay rigid'}
    (ROOT/'evidence'/'build-results.json').write_text(json.dumps(results,indent=2)+'\n')

if __name__=='__main__':main()
