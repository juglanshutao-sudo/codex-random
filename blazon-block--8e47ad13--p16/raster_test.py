"""Independently measure whether the counterchanged charge swaps both field inks."""
import subprocess
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image

ROOT = Path(__file__).resolve().parent
AZURE, ARGENT, SABLE = (55,90,119), (245,234,212), (40,43,40)
opposite = {AZURE:ARGENT, ARGENT:AZURE}
background = (ROOT/"examples/counterproof.blz").read_text().split("  charge tern",1)[0]

def render(source, directory):
    inp, out = directory/"sample.blz", directory/"sample.svg"
    inp.write_text(source)
    subprocess.run(["node",ROOT/"print.js",inp,out],check=True)
    png = subprocess.check_output(["inkscape",str(out),"--export-type=png","--export-filename=-"],
                                  stderr=subprocess.PIPE)
    with Image.open(BytesIO(png)) as image:
        return image.convert("RGB")

with TemporaryDirectory() as tmp:
    path = Path(tmp)
    base=render(background,path)
    control=render('plate "Stencil"\n  field argent\n  charge tern sable at heart\n',path)
    fixed=render(background+'  charge tern azure at heart\n',path)
    swap=render(background+'  charge tern counterchanged at heart\n',path)
    counts=[0,0,0,0]
    visible_fixed=0
    for y in range(126,320):
        for x in range(51,230):
            under=base.getpixel((x,y))
            # Measure only the solid interior of both inks and the independently
            # rendered stencil. Fractional coverage at boundaries is excluded.
            if under not in opposite or control.getpixel((x,y))!=SABLE:
                continue
            # The two pairs of region clips antialias at their shared seam.
            if abs(x-140.5)<2 or abs(y-224.5)<2:
                continue
            assert swap.getpixel((x,y))==opposite[under],(x,y,under,swap.getpixel((x,y)))
            assert fixed.getpixel((x,y))==AZURE
            visible_fixed += fixed.getpixel((x,y))!=under
            counts[2*(y>224.5)+(x>140.5)] += 1
    assert min(counts)>25,counts
    assert 0<visible_fixed<sum(counts)
    print("Interior stencil samples by quarter (TL, TR, BL, BR):",*counts)
    print("Visibly changed samples, fixed ink:",visible_fixed,"counterchanged:",sum(counts))
