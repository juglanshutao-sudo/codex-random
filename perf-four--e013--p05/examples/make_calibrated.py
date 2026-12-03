"""Generate a two-axis marked coupon and a separately resized real scan."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw
from make_scan import specimen


BASE=Path(__file__).parent


def reference(target, im, x, y, kind, source):
    im.save(BASE/(target+'.png'))
    doc={'source':source,'kind':kind,'size_px':list(im.size),
         'sha256':hashlib.sha256((BASE/(target+'.png')).read_bytes()).hexdigest(),
         'x':x,'y':y}
    (BASE/(target+'.json')).write_text(json.dumps(doc,indent=2)+'\n',encoding='utf-8')


def segment(a,b,length):
    return {'start_px':a,'end_px':b,'length_mm':length,'endpoint_error_px':.5,'length_error_mm':0}


if __name__=='__main__':
    im=specimen(dpi=254,missing=True)
    d=ImageDraw.Draw(im)
    d.rectangle((54,64,348,305),fill='#e6d9b6')
    d.line((75,83,275,83),fill='#345953',width=1)
    d.line((75,83,75,283),fill='#345953',width=1)
    for k in range(21):
        tail=10 if k%5==0 else 4
        d.line((75+10*k,83,75+10*k,83+tail),fill='#345953')
        d.line((75,83+10*k,75+tail,83+10*k),fill='#345953')
    d.text((102,119),'20 mm per axis',fill='#345953',font_size=18)
    d.text((102,151),'Marked before resampling',fill='#345953',font_size=12)
    im=im.resize((546,292),Image.Resampling.LANCZOS)
    reference('ruler-coupon',im,segment([97,66],[357,66],20),segment([97,66],[97,226],20),
              'generated_marks','Two 20 mm traces on the 254 dpi generated coupon, then x1.30 and y0.80 resize.')
    with Image.open(BASE/'adams-600.jpg') as real:
        im=real.resize((891,482), Image.Resampling.LANCZOS)
    reference('adams-stretched',im,segment([90,45],[540,45],12.7),segment([90,45],[90,270],12.7),
              'inherited_scale','Original 300-pixel spans at stated 600 dpi (=12.7 mm); spans mapped to the resized scan. No physical ruler on the original.')
