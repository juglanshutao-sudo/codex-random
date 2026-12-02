"""Three-state 180 × 120 study. Run from any working directory."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageChops

HERE = Path(__file__).resolve().parent
paper = (247, 232, 194)
inks = [(224, 155, 50), (184, 62, 43), (37, 53, 72)]
base = Image.new("1", (180, 120))
p = ImageDraw.Draw(base)
p.polygon([(7,42),(49,17),(93,38),(89,45),(8,48)],fill=255)
p.rectangle((14,45,80,94),fill=255)
p.polygon([(5,92),(91,81),(168,95),(167,103),(9,108)],fill=255)
p.line((79,17,165,31),fill=255,width=2)
for x,y,r in ((95,36,8),(120,44,9),(146,44,8)):
    p.ellipse((x-r,y-r,x+r,y+r),fill=255)
    p.line((x,y-r-7,x,y+r+6),fill=255,width=2)
p.ellipse((117,57,130,70),fill=255)
p.polygon([(109,74),(115,66),(126,66),(135,80),(144,69),(149,72),(139,88),(129,86),(130,96),(104,97)],fill=255)
states = [base]
for cuts in (((19,49,66,66),(21,75,69,81),(92,32,99,37),(118,39,122,46)),
             ((20,67,74,72),(24,83,60,90),(117,57,123,64),(142,41,147,47))):
    state=states[-1].copy()
    d=ImageDraw.Draw(state)
    for x0,y0,x1,y1 in cuts:
        d.rectangle((x0,y0,x1,y1),fill=0)
    states.append(state)
layers=[]
sheet=Image.new('RGB',base.size,paper)
report=[]
for i,(mask,ink) in enumerate(zip(states,inks)):
    mask.save(HERE/f'block-{i+1}.png')
    sheet.paste(ink,mask=mask); layers.append(sheet.copy())
    sheet.save(HERE/f'impression-{i+1}.png')
    row={'state':i+1,'relief_pixels':mask.histogram()[255]}
    if i:
        old=states[i-1]
        assert ImageChops.logical_and(mask,ImageChops.invert(old)).getbbox() is None
        loss=ImageChops.logical_xor(mask,old)
        x,y=next((x,y) for y in range(mask.height) for x in range(mask.width) if loss.getpixel((x,y)))
        row.update(cut_pixels=loss.histogram()[255],sample_xy=[x,y],retained_rgb=sheet.getpixel((x,y)))
        assert row['cut_pixels']>0 and sheet.getpixel((x,y))==inks[i-1]
    report.append(row)
(HERE/'observations.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
