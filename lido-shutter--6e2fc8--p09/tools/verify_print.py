"""Check the actual PDF mask and embedded paper against a fresh rendering of the score."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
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
            for quarter in range(4):
                values=[paper.getpixel((80+x,867))[0] for x in holes if x//240==quarter]
                assert sum(values)/len(values) > 226 if quarter==phase else sum(values)/len(values)<26
            print(f'{slug:4s} frame {"ABCD"[phase]}: 124800 exposed RGB pixels exact; active witness {"ABCD"[phase]}')
        err=ImageStat.Stat(ImageChops.difference(plate,paper.crop((80,320,1040,840)))).mean
        assert max(err)<2
        print('  rendered-paper RGB mean absolute error:',*[round(e,3) for e in err])
print('4 A4 pages. 12 frame matches. 1,497,600 sampled pixels verified.')
