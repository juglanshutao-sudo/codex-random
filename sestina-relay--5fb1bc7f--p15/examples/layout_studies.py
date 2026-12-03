"""Compare four typesetting systems using the original manuscript's actual opening."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[1]
b = json.loads((ROOT/'examples/edition/baseline.json').read_text())
fonts = Path('/usr/share/fonts/truetype')
def face(size, style='serif'):
    file = {'serif':'liberation2/LiberationSerif-Regular.ttf',
            'sans':'dejavu/DejaVuSans.ttf', 'italic':'liberation2/LiberationSerif-Italic.ttf'}[style]
    return ImageFont.truetype(str(fonts/file), size)
board = Image.new('RGB', (1160, 824), '#d5d1c5')
d = ImageDraw.Draw(board)
for i, (title, label) in enumerate([('Continuous text', 'I'), ('Parallel stanzas','II'),
                                     ('Genetic edition','III'), ('Reading folio','IV')]):
    x, y = 18+(i%2)*570, 18+(i//2)*400
    d.rectangle([x,y,x+554,y+383], fill='#fffcf3')
    def text(x1,y1,s,size=15,style='serif',fill='#252820'):
        d.text((x+x1,y+y1),s,font=face(size,style),fill=fill)
    text(22,15,label+'  /  '+title,15,'sans','#1a5551')
    d.line([x+22,y+44,x+532,y+44],fill='#aaa38f')
    text(22,55,b['title'],33)
    if i==0:
        for n,k in enumerate([f'{s}.{j}' for s in ('I','II') for j in range(1,7)]):
            text(22,108+n*20,b['fields'][k],16)
    elif i==1:
        for j,sec in enumerate(['I','II']):
            left=22+258*j
            text(left,108,sec,17,'italic')
            for n in range(1,7):
                entry=b['fields'][f'{sec}.{n}']
                words=entry.split()
                lines=['']
                for word in words:
                    if d.textlength((lines[-1]+' '+word).strip(),font=face(14))>230:
                        lines.append(word)
                    else:
                        lines[-1]=(lines[-1]+' '+word).strip()
                for k,v in enumerate(lines):
                    text(left,140+(n-1)*33+k*14,v,14)
    elif i==2:
        samples=[('Shared seed','The ticket clerk sets down the old brass gong.'),
                 ('Kit Vale','They bring a padded case for the fog horn.'),
                 ('Nell Ward',b['fields']['I.1'])]
        for j,(name,v) in enumerate(samples):
            text(23,110+55*j,name,12,'sans','#865534')
            text(23,128+55*j,v,17)
        text(23,305,'I.1   Adopted from Nell Ward',15,'italic','#1a5551')
    else:
        text(22,102,'Nell Ward · Kit Vale',16,'italic','#795940')
        text(22,148,'I',14,'italic','#865534')
        for n in range(1,7):
            text(51,147+22*(n-1),b['fields'][f'I.{n}'],17)
        d.line([x+22,y+330,x+532,y+330],fill='#aaa38f')
        text(22,341,'bell · mud · glass · rope · salt · light',13,'sans')
board.save(ROOT/'evidence/layout-studies.png')
