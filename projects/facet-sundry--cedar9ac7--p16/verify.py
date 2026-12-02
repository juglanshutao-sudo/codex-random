"""Verify reproduction, scene edits, supported profiles and invalid input handling."""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from cut import PROFILES, RENDERER, cut_slope

ROOT=Path(__file__).resolve().parent


def run(output,*args,success=True):
    result=subprocess.run([sys.executable,str(ROOT/'cut.py'),str(output),*map(str,args)],
                          capture_output=True,text=True)
    if success != (result.returncode==0):
        raise AssertionError(result.stderr or result.stdout)


def pixels(path):
    with Image.open(path) as image:
        return np.array(image)


def different_pixels(a,b):
    return int(np.any(a!=b,axis=2).sum())


def verify():
    with tempfile.TemporaryDirectory(prefix='facet-sundry-') as temp:
        work=Path(temp)
        target=work/'proof.png'
        run(target,'--width',800)
        assert target.read_bytes()==(ROOT/'plates/preview.png').read_bytes()
        with Image.open(target) as image:
            recipe=json.loads(image.info['Recipe'])
            assert image.size==(800,1000) and abs(image.info['dpi'][0]-300)<.1
            assert recipe['renderer_version']==RENDERER and recipe['profile']=='terrace'
            assert recipe['scene_sha256']==hashlib.sha256((ROOT/'breakwater.json').read_bytes()).hexdigest()
        rect=[[130,160],[650,160],[650,640],[130,640]]
        scene=work/'custom.json'
        def set_vertices(v):
            scene.write_text(json.dumps({'format':1,'pieces':[{'vertices':v,'glass':'teal','bevel':1.0}]}))
        def sample(*flags):
            run(target,'--width',480,'--scene',scene,*flags)
            return pixels(target)
        set_vertices(rect)
        original=sample()
        set_vertices(rect[1:]+rect[:1])
        assert different_pixels(original,sample())==0
        set_vertices(rect[::-1])
        assert different_pixels(original,sample('--light',395))==0
        shade=sample('--light',145)
        # The sky above the slab is static and the inner glass bevel really changes.
        assert different_pixels(original[29:108],shade[29:108])==0
        assert different_pixels(original[140:208,96:142],shade[140:208,96:142])>30
        classic=sample('--profile','classic')
        variants={p:different_pixels(classic[29:489],sample('--profile',p)[29:489])
                  for p in PROFILES}
        assert variants['single']>50 and variants['terrace']>50 and variants['classic']==0
        width_diff=different_pixels(original[29:489],sample('--bevel',27)[29:489])
        palette_diff=different_pixels(original[29:489],sample('--palette','ember')[29:489])
        set_vertices([[160,160],[650,160],[650,640],[130,640]])
        outline_diff=different_pixels(original[29:489],sample()[29:489])
        assert min(width_diff,palette_diff,outline_diff)>50
        previous=target.read_bytes()
        set_vertices([rect[0],rect[2],rect[1],rect[3]])
        run(target,'--scene',scene,success=False)
        run(target,'--light','nan',success=False)
        run(target,'--width',5001,success=False)
        assert target.read_bytes()==previous
        # Two actual treads (inside the nominal cut) have zero slope.
        distances=np.array([.345,.77])
        assert np.allclose(cut_slope(distances,12,4.32,'terrace'),0)
        assert np.all(cut_slope(distances,12,4.32,'classic')>0)
        print(json.dumps(dict(reprint='byte-identical',cyclic_and_reversed='pixel-identical',
                              geometry_changed=outline_diff,width_changed=width_diff,
                              palette_changed=palette_diff,profiles_vs_classic=variants,
                              two_flat_treads=True,invalid_input_preserved_original=True),indent=2))
    with Image.open(ROOT/'plates/breakwater.png') as image:
        image.load()
        assert image.size==(3600,4500) and abs(image.info['dpi'][0]-300)<.1


if __name__=='__main__':
    verify()
