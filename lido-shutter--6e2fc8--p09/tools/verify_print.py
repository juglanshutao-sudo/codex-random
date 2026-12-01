"""Check the actual PDF mask and embedded paper against a fresh rendering of the score."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from math import hypot
import fitz
from PIL import Image, ImageChops, ImageStat
from artwork import SCENES
from build import frames

ROOT=Path(__file__).resolve().parents[1]
document=fitz.open(ROOT/'print/after-the-lido.pdf')
assert len(document)==4
# Delivered specification, independently converted from mm to integer raster coordinates.
pxmm=16/3
scale=pxmm*25.4/72
def raster(page):
    pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
    return Image.frombytes('RGB',(pix.width,pix.height),pix.samples)

assert all(abs(p.rect.width*25.4/72-210)<.001 and abs(p.rect.height*25.4/72-297)<.001 for p in document)
mask=raster(document[3]).convert('L')
for page in document:
    segments=[item for drawing in page.get_drawings() for item in drawing['items'] if item[0]=='l']
    mm_per_pt=25.4/72
    assert any(abs(abs(a.x-b.x)*mm_per_pt-50)<.001 and a.y==b.y for _,a,b in segments)
    assert any(abs(abs(a.y-b.y)*mm_per_pt-20)<.001 and a.x==b.x for _,a,b in segments)

def gauges(paper,shift=0,shear=0,stretch=0):
    # Invert the transform of the film. Read the composited light, using
    # actual PDF ink/clear samples for BOTH the film and the printed test band.
    result=[]
    for y in (288,867):
        for start in (0,832):
            intensities=[]
            for band in range(4):
                xs=range(start+band*32,start+(band+1)*32)
                light=0
                for x in xs:
                    source=round((x-shift-(y-288)*shear)/(1+stretch))
                    light+=paper.getpixel((80+x,y))[0]*mask.getpixel((80+source,y))/255**2
                intensities.append(light)
            total=sum(intensities)
            result.append(tuple(round(v/total,2) for v in intensities))
    return result
with TemporaryDirectory() as directory:
    for scene,(slug,_,_) in enumerate(SCENES):
        page=document[scene]
        xref=page.get_images()[0][0]
        plate=Image.open(BytesIO(document.extract_image(xref)['image'])).convert('RGB')
        assert plate.size==(960,520)
        assert ImageChops.difference(plate,Image.open(ROOT/'media'/f'{slug}-weave.png')).getbbox() is None
        paper=raster(page)
        source=frames(scene,Path(directory))
        for phase,original in enumerate(source):
            # Recover holes from brightness in the rendered film, translated to the right.
            holes=[x for x in range(960) if mask.getpixel((80+x-4*phase,580))>220]
            assert len(holes)==240
            assert holes[:4]==list(range(phase*4,phase*4+4))
            assert all(x%16 in range(phase*4,phase*4+4) for x in holes)
            for x in holes:
                assert plate.crop((x,0,x+1,520)).tobytes()==original.crop((x,0,x+1,520)).tobytes()
            # The paper witness physically combines with the same shifted film.
            assert all(group[phase]>.97 for group in gauges(paper,shift=phase*4))
            strip=Image.open(ROOT/'media'/f'{slug}-proof.png').convert('RGB')
            assert ImageChops.difference(strip.crop((0,phase*520,960,(phase+1)*520)),original).getbbox() is None
            print(f'{slug:4s} frame {"ABCD"[phase]}: 124800 exposed RGB pixels exact; active witness {"ABCD"[phase]}')
        err=ImageStat.Stat(ImageChops.difference(plate,paper.crop((80,320,1040,840)))).mean
        assert max(err)<2
        print('  rendered-paper RGB mean absolute error:',*[round(e,3) for e in err])
paper=raster(document[0])
cases=[
    ('registered B',dict(shift=4),[1,1,1,1]),
    ('half-slot translation',dict(shift=2),None),
    ('0.396 degree skew',dict(shear=4/579),[0,0,1,1]),
    ('0.45% film stretch',dict(stretch=.0045),[0,1,0,1]),
]
for name,transform,expected in cases:
    observations=gauges(paper,**transform)
    if expected is None:
        assert all(abs(g[0]-.5)<.03 and abs(g[1]-.5)<.03 for g in observations)
    else:
        assert all(g[phase]>.94 for g,phase in zip(observations,expected))
    print(name,'TL/TR/BL/BR normalized A-D:',observations)
print('4 A4 pages. Physical ruler dimensions 50 x 20 mm verified on all pages.')
print('12 frame matches. 1,497,600 sampled pixels verified. Four registration cases PASS.')
