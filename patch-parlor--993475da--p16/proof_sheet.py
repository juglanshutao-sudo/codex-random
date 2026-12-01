"""Render the example contact sheet from the actual exported PNGs."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent


def font(name, size):
    try:
        return ImageFont.truetype(name, size=size)
    except OSError:
        return ImageFont.load_default(size=size)


def draw_sheet(path):
    paper = '#f3f0e6'
    ink = '#253128'
    quiet = '#546456'
    amber = '#ecb44b'
    canvas = Image.new('RGB',(1140, 806),paper)
    draw = ImageDraw.Draw(canvas)
    display = font('DejaVuSerif.ttf',53)
    body = font('DejaVuSans.ttf',17)
    label = font('DejaVuSansMono.ttf',14)
    small = font('DejaVuSansMono.ttf',12)
    draw.rectangle((0,0,1140,108),fill=ink)
    draw.text((28,15),'Patch Parlor',font=display,fill=paper)
    draw.text((31,80),'Photographic texture studies',font=body,fill=paper)
    draw.text((1110,82),'224 × 224 px originals   /   460 × 264 px quilts',
              anchor='ra',font=label,fill=amber)
    columns = [(30,147,'SOURCE'), (197,288,'RANDOM PASTE'), (507,288,'QUILT'), (817,288,'CUT BOUNDARIES')]
    for x,_,title in columns:
        draw.text((x,126),title,font=label,fill=quiet)
    for index,name in enumerate(('gravel','grass','brick')):
        trace = json.loads((ROOT/'examples'/name/'trace.json').read_text())
        y = 155+213*index
        src = Image.open(ROOT/'samples'/f'{name}.png').convert('RGB')
        thumb = src.resize((147,147),Image.Resampling.LANCZOS)
        canvas.paste(thumb,(30,y))
        for (x,width,_),file in zip(columns[1:],('naive','quilt','seams')):
            with Image.open(ROOT/'examples'/name/(file+'.png')) as work:
                thumb = work.resize((width,165),Image.Resampling.LANCZOS)
                canvas.paste(thumb,(x,y))
        draw.text((30,y+153),name.capitalize(),font=body,fill=ink)
        cfg = trace['settings']
        draw.text((30,y+180),f"seed {cfg['seed']}",font=small,fill=quiet)
        for (x,_,_),kind in zip(columns[1:3],('naive','quilt')):
            v = trace[kind]['mean_junction_rgb_jump']
            draw.text((x,y+174),f'Mean edge jump  {v:.1f}',font=small,fill=quiet)
        draw.text((817,y+174),f"Patch {cfg['patch']} px  /  overlap {cfg['overlap']} px",
                  font=small,fill=quiet)
        draw.line((30,y+204,1110,y+204),fill='#c3c8b9')
    canvas.save(path)


def draw_brick_comparison(path):
    from masonry_study import hard_paste
    import patch_parlor as pp

    structured = ROOT/'examples/brick-exhaustive'
    trace = json.loads((structured/'trace.json').read_text())
    src = pp.read_source(ROOT/'samples/brick.png')
    hard, labels = hard_paste(src,trace)
    hard_jump = pp.junction_stats(hard,labels)['mean_junction_rgb_jump']
    previous = json.loads((ROOT/'examples/brick/trace.json').read_text())
    panels = [
        ('Random paste', ROOT/'examples/brick/naive.png', previous['naive']),
        ('Selected positions, hard paste', Image.fromarray(hard), {'mean_junction_rgb_jump':hard_jump}),
        ('Sampled search + cut', ROOT/'examples/brick/quilt.png', previous['quilt']),
        ('Exhaustive search + cut', structured/'quilt.png', trace['quilt']),
    ]
    paper, ink = '#f3f0e6','#253128'
    canvas = Image.new('RGB',(988,780),paper)
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0,0,988,82),fill=ink)
    draw.text((23,12),'Brickwork',font=font('DejaVuSerif.ttf',44),fill=paper)
    draw.text((964,39),'ONE SAMPLE  /  FOUR COMPOSITES',font=font('DejaVuSansMono.ttf',15),
              fill='#ecb44b',anchor='ra')
    for index,(name,image,stats) in enumerate(panels):
        col,row = index%2,index//2
        x,y = 23+col*482, 98+row*336
        draw.text((x,y),name,font=font('DejaVuSans.ttf',20),fill=ink)
        if isinstance(image,Path):
            with Image.open(image) as opened:
                canvas.paste(opened,(x,y+35))
        else:
            canvas.paste(image,(x,y+35))
        jump=stats['mean_junction_rgb_jump']
        draw.text((x,y+306),f'Mean boundary jump  {jump:.2f}',font=font('DejaVuSansMono.ttf',14),fill=ink)
    canvas.save(path)


if __name__ == '__main__':
    draw_sheet(ROOT/'evidence'/'contact-sheet.png')
    draw_brick_comparison(ROOT/'evidence'/'brick-comparison.png')
