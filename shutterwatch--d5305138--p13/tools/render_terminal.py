"""Optional Pillow renderer for captured terminal text. This is not a screenshot."""
import argparse
from pathlib import Path
import re
import unicodedata

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--last-screen',action='store_true')
    parser.add_argument('--max-lines',type=int,default=42)
    parser.add_argument('--mono',default='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf')
    parser.add_argument('--cjk',default='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    args=parser.parse_args()
    from PIL import Image, ImageDraw, ImageFont
    text=args.input.read_bytes().decode('utf-8','replace').replace('\r','')
    if args.last_screen:text=text.split('\x1b[2J\x1b[H')[-1]
    text=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',text)
    lines=text.strip().splitlines()[:args.max_lines]
    display=lambda line:sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in line)
    columns=max(80,min(110,max(map(display,lines),default=80)))
    cell,leading,pad,head=12,27,28,64
    image=Image.new('RGB',(columns*cell+2*pad,len(lines)*leading+2*pad+head),(16,21,23))
    draw=ImageDraw.Draw(image)
    mono=ImageFont.truetype(args.mono,19)
    cjk=ImageFont.truetype(args.cjk,19)
    small=ImageFont.truetype(args.mono,14)
    draw.text((pad,18),'SHUTTERWATCH / TERMINAL OUTPUT RENDER',fill=(141,186,169),font=small)
    draw.text((pad,40),'Captured application text. Not a browser or desktop screenshot.',fill=(145,154,152),font=small)
    for row,line in enumerate(lines):
        x=pad
        for char in line:
            wide=unicodedata.east_asian_width(char) in 'WF'
            draw.text((x,head+pad+row*leading),char,fill=(221,226,220),font=cjk if wide else mono)
            x+=cell*(2 if wide else 1)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    image.save(args.output)
    print(f'{args.output}: {image.width}x{image.height}; captured text rendering, not screenshot')

if __name__=='__main__':
    main()
