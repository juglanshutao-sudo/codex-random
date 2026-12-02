"""Make the editorial proof card from the already saved output files."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root=Path(__file__).resolve().parent
proof=root/'examples/tide-proof'
sheet=Image.new('RGB',(1032,558),'#eeeae2')
d=ImageDraw.Draw(sheet)
def label(x,y,s,size,color='#242831'):
    d.text((x,y),s,font=ImageFont.load_default(size),fill=color)
def paste(filename,x,y,w,h):
    with Image.open(proof/filename) as im:
        sheet.paste(im.convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(x,y))

label(24,13,'Filter Folio',36)
label(750,26,'Tide study   /   two-filter proof',18)
d.line((24,70,1008,70),fill='#333840',width=1)
paste('composite.png',24,89,600,360)
label(24,459,'HIGH WATER / LOW WATER',23)
label(24,492,'A signal pier crosses the exposed channels of the ebb tide.',15)
label(24,522,'Composite PNG    /    600 x 360 px    /    simulated filter response',13)
for idx,(view,title) in enumerate([('red','Red filter   /   high water'),('cyan','Cyan filter   /   low water')]):
    x=648
    y=89+idx*226
    paste(view+'-proof.png',x,y,240,144)
    paste(view+'-error.png',904,y,104,63)
    label(904,y+68,'Residual',13)
    label(x,y+150,title,19)
label(648,532,'Dark: near zero   /   aqua: too dark   /   coral: too bright',13)
sheet.save(root/'preview.png')
