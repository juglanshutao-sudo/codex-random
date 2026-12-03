"""A reader's broadside, composed only from the located printable strips."""
from PIL import Image, ImageDraw, ImageFont
from edition import project

IVORY='#f3eee2'
INK='#273f3c'
RUST='#9c4931'
FONT_PATH='/usr/share/fonts/truetype/dejavu/'


def font(size,serif=False):
    try:
        name='DejaVuSerif' if serif else 'DejaVuSans'
        return ImageFont.truetype(FONT_PATH+name+'.ttf',size)
    except OSError:
        return ImageFont.load_default(size=size)


def broadside(directory,spec,strips):
    scenes=[project(spec,strips,fan) for fan in (1,0,-1)]
    heights=[round(im.height*.91) for im in scenes]
    w=1330
    h=sum(heights)+390
    page=Image.new('RGB',(w,h),IVORY)
    d=ImageDraw.Draw(page)
    d.text((61,28),'BOOK ARTS     /     FORE-EDGE STUDY',fill=RUST,font=font(17))
    d.text((60,51),'The tidal station',font=font(63,True),fill=INK)
    d.text((w-67,72),f'{spec["leaves"]} LEAVES',anchor='ra',font=font(22),fill=INK)
    d.text((w-67,105),'Three impressions from the printed folds',anchor='ra',font=font(15),fill=INK)
    d.line((61,145,w-62,145),fill=INK,width=1)
    row_y=167
    for im,height,name,reading,no in zip(scenes,heights,
          ['The mudflats','The crossing','First light in the lantern'],
          ['RECTO   /   FAN FORWARD','FORE-EDGE   /   CLOSED','VERSO   /   FAN BACK'],
          ['I','II','III']):
        d.text((64,row_y),f'{no}.   {name}',font=font(25,True),fill=INK)
        d.text((w-66,row_y+7),reading,anchor='ra',font=font(15),fill=RUST)
        y=row_y+42
        page.paste(im.resize((1201,height),Image.Resampling.LANCZOS),(64,y))
        row_y=y+height+22
    d.line((61,row_y+2,w-62,row_y+2),fill=INK,width=1)
    d.text((64,row_y+13),'TIDAL STATION     /     Digital reconstruction from the A4 plates',font=font(14),fill=INK)
    page.save(directory/'triptych.png',optimize=True)
    frames=[]
    for count in (list(range(0,11))+[10]*3+list(range(9,-11,-1))+[-10]*3+list(range(-9,1))):
        im=project(spec,strips,count/10,px_mm=5)
        # Fixed frame across views, including custom editions.
        frame_h=round(spec['leaves']*(spec['band_mm']+spec['stock_mm'])*5)+90
        frame=Image.new('RGB',(700,frame_h),IVORY)
        pen=ImageDraw.Draw(frame)
        pen.text((20,10),'THE TIDAL STATION',font=font(18,True),fill=INK)
        pen.text((680,16),f'FAN {count/10:+.1f}    /    {count*9:+d} deg',anchor='ra',font=font(12),fill=INK)
        frame.paste(im,((700-im.width)//2,44+(frame_h-60-im.height)//2))
        frames.append(frame)
    frames[0].save(directory/'fan.gif',save_all=True,append_images=frames[1:],
                   duration=115,loop=0,optimize=True,disposal=2)
