"""Numerical checks on the printed default folio plus a different, partial final plate."""
from pathlib import Path
from tempfile import TemporaryDirectory

import fitz
from PIL import Image, ImageChops, ImageStat
from reportlab.lib.units import mm

from edition import project,read_edition,verify,write_edition
from foldguide import make_guide
from registration import misregister


def inspect_bench(directory,spec):
    # Measure printable geometry on the final PDF, not its generation constants.
    with fitz.open(directory/'fold-guide.pdf') as guide:
        assert len(guide)==3
        assert len(guide[1].get_images())==2
        coupon=guide[2]
        assert abs(coupon.rect.width/mm-210)<.01
        assert abs(coupon.rect.height/mm-297)<.01
        segments=[]
        for path in coupon.get_drawings():
            for item in path['items']:
                if item[0]=='l':
                    segments.append(tuple(round(v/mm,3) for p in item[1:3] for v in p))
        assert (19.,69.,69.,69.) in segments and (172.,59.,172.,79.) in segments
        y=96+spec['depth_mm']
        f2=round(y+spec['stock_mm'],3)
        assert (38.65,y,34.6,y) in segments and (38.65,f2,36.2,f2) in segments
        colors=[(223,172,106),(114,156,147),(53,78,105)]
        probes=[y-spec['band_mm']/2,y+spec['stock_mm']/2,f2+spec['band_mm']/2]
        for y_mm,rgb in zip(probes,colors):
            box=fitz.Rect(70*mm,(y_mm-.03)*mm,70.5*mm,(y_mm+.03)*mm)
            pix=coupon.get_pixmap(matrix=fitz.Matrix(10,10),clip=box,alpha=False)
            assert max(abs(a-b) for a,b in zip(pix.pixel(pix.width//2,pix.height//2),rgb))<3
    print('Workshop PDF: two actual plate crops, A4 coupon, 50/20 mm gauges, pair of score lines and all three ink centres verified.')


def inspect_error_boundaries():
    # A 1 / 0.8 / 1 mm witness with unique solid inks has exact expected limits.
    inks=('red','green','blue')
    strip=Image.new('RGB',(2,56))
    for (lo,hi),col in zip(((0,20),(20,36),(36,56)),inks):
        strip.paste(col,(0,lo,2,hi))
    spec={'band_mm':1.,'stock_mm':.8}
    for off,expected_rgb in ((.8,(0,0,255)),(-.8,(255,0,0))):
        sample=misregister(spec,[strip],off)[0]
        assert sample.crop((0,20,2,36)).getcolors()==[(32,expected_rgb)]
    a,b=misregister(spec,[strip,strip],.2,True)
    assert a.getpixel((0,0))==(255,0,0) and b.getpixel((0,0))==(255,255,255)
    assert misregister(spec,[strip],1.)[0].crop((0,36,2,56)).getcolors()==[(40,(255,255,255))]
    print('Exact witness: +/-0.80 mm replaces all edge ink, +1.00 mm exposes blank verso, alternating sign verified.')


def inspect(directory):
    spec,strips=read_edition(directory)
    inspect_bench(directory,spec)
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
    inspect_error_boundaries()
    inspect(Path(__file__).resolve().parent/'edition')
    with TemporaryDirectory() as t:
        other=Path(t)
        sample=write_edition(other,11,1.4,.65)
        make_guide(other,sample)
        inspect(other)
        try:
            write_edition(other,120,3,.8)
        except ValueError as exc:
            print('Impossible staircase rejected:',exc)
        else:
            raise AssertionError('Invalid fan was accepted')
