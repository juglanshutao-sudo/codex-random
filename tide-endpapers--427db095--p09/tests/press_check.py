"""Independently decode PDF page boxes and embedded print images."""
import hashlib
from pathlib import Path
from PIL import Image, ImageChops
from pypdf import PdfReader

def check_pdf(path, plates):
    reader=PdfReader(path, strict=True)
    assert len(reader.pages)==2
    reports=[]
    boxes={'/MediaBox':(0,0,297,210), '/TrimBox':(48.5,45,248.5,165), '/BleedBox':(45.5,42,251.5,168)}
    for page, plate in zip(reader.pages, plates, strict=True):
        for name, expected in boxes.items():
            actual=[float(v)*25.4/72 for v in page[name]]
            assert max(abs(a-b) for a,b in zip(actual,expected))<0.001
        image=page['/Resources']['/XObject']['/Art']
        size=(image['/Width'],image['/Height'])
        assert size==(2472,1512)
        rgb=Image.frombytes('RGB',size,image.get_data())
        trimmed=rgb.crop((36,36,2436,1476))
        with Image.open(plate) as original:
            difference=ImageChops.difference(trimmed, original.convert('RGB'))
            assert difference.getbbox() is None
        # Each of the four genuine bleed strips must differ from a repeated edge.
        w,h=size
        strips=[
            ((0,36,36,h-36),(36,36,37,h-36)),
            ((w-36,36,w,h-36),(w-37,36,w-36,h-36)),
            ((36,0,w-36,36),(36,36,w-36,37)),
            ((36,h-36,w-36,h),(36,h-37,w-36,h-36)),
        ]
        changed=[]
        for rect,border in strips:
            bleed=rgb.crop(rect)
            edge=rgb.crop(border).resize(bleed.size,Image.Resampling.NEAREST)
            diff=ImageChops.difference(bleed,edge)
            pixels=sum(1 for p in diff.get_flattened_data() if p!=(0,0,0))
            assert pixels>0
            changed.append(pixels)
        reports.append({'trim_rgb_sha256':hashlib.sha256(trimmed.tobytes()).hexdigest(),'matches_png':True,'non_extruded_pixels_left_right_top_bottom':changed})
    return {'pages':2,'media_mm':[297,210],'trim_mm':[200,120],'bleed_mm':3,'embedded_rasters':reports,'file_bytes':Path(path).stat().st_size}
