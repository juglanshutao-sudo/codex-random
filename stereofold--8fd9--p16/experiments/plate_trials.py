"""Build the calibrated reference plate and compare the two verification modes."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import random
import sys
import tempfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from recover import recover, window_policy
from stereofold import main


def gauge():
    w,h = 720,288
    out = bytearray()
    # Four rectangular terraces have three fixed depths, with wider clean
    # landings for a reader learning to fuse and corners for occlusion tests.
    for y in range(h):
        for x in range(w):
            value = 0
            if 122 < x < 599 and 48 < y < 243:
                value = 146
            if (234 < x < 489 and 87 < y < 203) or (328 < x < 394 and 68 < y < 219):
                value = 255
            out.append(value)
    return f'P5\n{w} {h}\n255\n'.encode()+out


def invocation(args):
    stream = io.StringIO()
    with contextlib.redirect_stdout(stream):
        code = main([str(a) for a in args])
    return code,stream.getvalue()


def measure(art, truth, geometry, near, far, policy):
    shifts, _, _, report = recover(art,near,far,policy)
    w,h = art.size
    gw,gh = report['grid']
    count = exact = close = 0
    for gy in range(gh):
        y = int((gy+0.5)*h/gh)
        for gx in range(gw):
            x = int((gx+0.5)*w/gw)
            s = shifts.getpixel((x,y))
            if s:
                count += 1
                if truth:
                    v = truth.getpixel((x,y))/255
                    z = geometry['far_mm']*(1-v) + geometry['near_mm']*v
                    reference = int(geometry['eye_mm']*z/(geometry['view_mm']+z)*geometry['dpi']/25.4+0.5)
                    exact += s == reference
                    close += abs(s-reference)<=1
    assert count == report['estimated_cells']
    return dict(eligible=report['eligible_cells'],estimated=count,
                unknown=report['unknown_interior_cells'],exact=exact if truth else None,
                within_1px=close if truth else None)


def fixed_policy(rgb,candidates):
    return 3,184,window_policy(rgb,candidates)[2]


def run(keep=None,policy=window_policy):
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        src = d/'gauge.pgm'
        src.write_bytes(gauge())
        bundle = keep or d/'gauge'
        code,_ = invocation(['render',src,bundle,'--seed','83','--palette','ink','--title','Fathom steps',
                             '--dpi','101.6','--eye-mm','60','--view-mm','300','--near-mm','150','--far-mm','300'])
        assert code == 0
        cfg = json.loads((bundle/'report.json').read_text())
        im = Image.open(bundle/'art.png').convert('RGB')
        truth = Image.open(bundle/'depth.pgm').copy()
        w,h = im.size
        mask = im.convert('L').point(lambda v: 255 if v>128 else 0)
        chroma = Image.composite(Image.new('RGB',im.size,(180,40,50)),Image.new('RGB',im.size,(40,110,50)),mask)
        transparent = im.convert('RGBA')
        transparent.putalpha(0)
        partial = im.convert('RGBA')
        partial.putpixel((5,5),(0,0,0,254))
        cases = [('original',im), ('two_inks_recolored',chroma), ('opaque_rgba',im.convert('RGBA')),
                 ('transparent',transparent), ('single_translucent_pixel',partial),
                 ('blank',Image.new('L',im.size,127))]
        for period in (2,4,5,10,20):
            cases.append((f'stripe_{period}',Image.frombytes('L',im.size,bytes(255*(x%period==0) for x in range(w))*h)))
        rng = random.Random(2026)
        noise = Image.frombytes('L',im.size,rng.randbytes(w*h)).point(lambda v: 255 if v>127 else 0)
        cases.append(('binary_noise',noise))
        result = {}
        for name, art in cases:
            path=d/'candidate.png'
            art.save(path)
            code,raw = invocation(['verify',bundle,'--art',path])
            outcome = json.loads(raw)
            result[name] = dict(exit=code,status=outcome['status'],expected_agreement=outcome.get('agreement'),
                                ambiguous_shifts_px=outcome.get('ambiguous_shifts_px'))
            expected = int(name not in ('original','two_inks_recolored','opaque_rgba'))
            assert code==expected, name
        bell = ROOT/'examples/pelagic-bell'
        g = json.loads((bell/'report.json').read_text())['geometry']
        data = dict(verification=result,blind_recovery={
            'gauge':measure(im,truth,cfg['geometry'],80,120,policy),
            'bell':measure(Image.open(bell/'art.png'),Image.open(bell/'depth.pgm'),g,66,114,policy),
            'stripes':measure(dict(cases)['stripe_2'],None,None,80,120,policy),
            'binary_noise':measure(noise,None,None,80,120,policy)})
        assert data['blind_recovery']['stripes']['estimated'] == 0
        return data


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--save-gauge',type=Path,help='保留可重印的三层校准纸样，目录须为新路径')
    p.add_argument('--fixed-window',action='store_true',help='复跑固定 7×7 门槛的初版对照')
    opts=p.parse_args()
    print(json.dumps(run(opts.save_gauge, fixed_policy if opts.fixed_window else window_policy),indent=2))
