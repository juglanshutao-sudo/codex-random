"""Independent closed-form chord test and export comparison for the second hit."""
import json
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from optics import first_hit_distances, intersections, mirror, reflect
from verify import ROOT, run


def check(output=None):
    # For a launch on a unit circle solve |p+td|²=1 analytically.
    angles = np.linspace(-np.pi,np.pi,65)
    starts = np.column_stack((np.cos(angles),np.sin(angles)))
    a = angles+np.pi+.42
    dirs = np.column_stack((np.cos(a),np.sin(a)))
    exact = -2*(starts*dirs).sum(axis=1)
    report = {}
    for count in (257,513,1025):
        t = np.linspace(-np.pi,np.pi,count)
        mesh = np.column_stack((np.cos(t),np.sin(t)))
        got = first_hit_distances(starts,dirs,mesh,3)
        report[f'circle_{count}_max_chord_error'] = float(abs(got-exact).max())
    assert report['circle_1025_max_chord_error'] < 1e-5
    assert np.all(first_hit_distances(starts,-dirs,mesh,3)==3)
    # Open half aperture: an axial ray leaves the mirror without another hit.
    open_mesh = mesh[(mesh[:,0]>=-1e-9)]
    assert first_hit_distances(np.array([[1.,0.]]),np.array([[-1.,0.]]),open_mesh,3)[0]==3
    forward = np.array([[1.,1.],[-1.,1.]])/np.sqrt(2)
    roots = np.array([[-1.,0.],[1.,0.]])
    assert np.isfinite(intersections(roots,forward,[2,2])).all()
    assert np.isnan(intersections(roots,forward,[2,1])).all()
    report['open_aperture_outward_and_one_leg_clips'] = 'pass'
    spec = json.loads((ROOT/'recipes/02-suture.json').read_text())
    t = np.deg2rad(np.linspace(*spec['mirror']['aperture'],401))
    p,tan = mirror(t,spec['mirror'])
    mesh,_ = mirror(np.linspace(t[0],t[-1],801),spec['mirror'])
    dirs = reflect(p,tan,spec['source'])
    distances = first_hit_distances(p,dirs,mesh,spec['reach'])
    report['suture_center_exposure'] = dict(rays=len(p),clipped=int((distances<spec['reach']).sum()),minimum_path=float(distances.min()))
    assert 0 < report['suture_center_exposure']['clipped'] < len(p)
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        src = temp/'suture.json'
        images = []
        for stop in [False,True]:
            spec['stop_at_mirror'] = stop
            src.write_text(json.dumps(spec))
            dest = temp/'render.png'
            run(src,dest,'--width',520)
            with Image.open(dest) as im:
                images.append(im.crop((0,31,520,483)))
        a,b = [np.array(im,dtype=float) for im in images]
        diff = np.abs(a-b)
        report['comparison_mean_abs_rgb'] = float(diff.mean())
        report['pixels_changed_by_more_than_five_codes'] = int((diff.max(axis=2)>5).sum())
        assert report['pixels_changed_by_more_than_five_codes']>500
        if output:
            proof = Image.new('RGB',(1040,490),'#ede9de')
            draw = ImageDraw.Draw(proof)
            for i,label in enumerate(['A   /   FREE FLIGHT','B   /   STOP AT NEXT MIRROR HIT']):
                draw.text((15+520*i,12),label,fill='#252320')
                proof.paste(images[i],(520*i,38))
            proof.save(output,quality=91)
    return report


if __name__=='__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--sheet',type=Path)
    args = ap.parse_args()
    print(json.dumps(check(args.sheet),indent=2))
