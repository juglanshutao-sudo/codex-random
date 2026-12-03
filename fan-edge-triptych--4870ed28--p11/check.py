"""Numerical checks on the printed default folio plus a different, partial final plate."""
from pathlib import Path
from tempfile import TemporaryDirectory

import fitz
from PIL import Image, ImageChops, ImageStat
from reportlab.lib.units import mm

from edition import project,read_edition,verify,write_edition


def inspect(directory):
    spec,strips=read_edition(directory)
    n=spec['leaves']
    digests=verify(directory)
    assert len(set(digests.values()))==3
    with fitz.open(directory/'leaves.pdf') as pdf:
        assert len(pdf)==(n+3)//4
        assert all(abs(p.rect.width-297*mm)<.01 and abs(p.rect.height-210*mm)<.01 for p in pdf)
        # Render into a real pixel buffer at roughly 720 dpi and inspect facets.
        # This examines the visible PDF composition, including anything overprinted.
        errs=[]
        for rec,strip in zip(spec['records'],strips):
            page=pdf[rec['sheet']-1]
            x0,y0,x1,y1=(v*mm for v in rec['rect_mm'])
            box=fitz.Rect(x0,y0,x1,y1)
            zoom=10
            pm=page.get_pixmap(matrix=fitz.Matrix(zoom,zoom),clip=box,alpha=False)
            got=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
            # Fit the measured crop, accounting for fractional clipping boundaries.
            region=((x0*zoom-pm.x),(y0*zoom-pm.y),(x1*zoom-pm.x),(y1*zoom-pm.y))
            region=(max(0.,region[0]),max(0.,region[1]),min(got.width,region[2]),min(got.height,region[3]))
            got=got.resize(strip.size,Image.Resampling.BOX,box=region)
            errs.append(sum(ImageStat.Stat(ImageChops.difference(got,strip)).mean)/3)
        assert max(errs)<10,errs
    for fan in (-1,-.6,0,.3,1):
        img=project(spec,strips,fan)
        assert img.width==1320 and img.height>0
    # Closed pages always show the same fore-edge whichever way they have been slid
    # when the camera looks squarely at it.
    assert ImageChops.difference(project(spec,strips,0),project(spec,strips,-.6,0)).getbbox() is None
    # Distinctive facets: remove the recto ink; closed and back views must be identical.
    altered=[s.copy() for s in strips]
    for s in altered:
        s.paste((247,9,232),(0,0,s.width,spec['face_rows']))
    for fan in (0,-.5,-1):
        assert ImageChops.difference(project(spec,strips,fan),project(spec,altered,fan)).getbbox() is None
    assert ImageChops.difference(project(spec,strips,.5),project(spec,altered,.5)).getbbox()
    print(f'{n} leaves, {(n+3)//4} A4 plates: sheet positions, 3 exact separations, 5 views, '
          f'occlusion probes passed; maximum visible-render RGB MAE {max(errs):.3f}/255')


if __name__=='__main__':
    inspect(Path(__file__).resolve().parent/'edition')
    with TemporaryDirectory() as t:
        other=Path(t)
        write_edition(other,11,1.4,.65)
        inspect(other)
        try:
            write_edition(other,120,3,.8)
        except ValueError as exc:
            print('Impossible staircase rejected:',exc)
        else:
            raise AssertionError('Invalid fan was accepted')
