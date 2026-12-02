"""Render a local screening ledger to a standalone, silent VP9 print.
Usage: python tools/print_sample.py evidence/example-ledger.json sample/harbour.webm
Pass --font for a CJK TrueType/OpenType font when fontconfig is unavailable."""
import argparse
import json
import math
from pathlib import Path
import subprocess
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
FILMS={'雾港来信':'harbour','天台的回信':'roof','纸月亮':'moon'}
W,H,FPS=840,386,4
def make_card(text,credit,font_path):
    image=Image.new('RGB',(W,H),'#242b27')
    draw=ImageDraw.Draw(image)
    font=ImageFont.truetype(font_path,36);small=ImageFont.truetype(font_path,18)
    lines=[];part=''
    for ch in text:
        if part and draw.textlength(part+ch,font)>W-156:lines.append(part);part=''
        part+=ch
    lines.append(part)
    top=(H-len(lines)*56-33)/2
    for i,line in enumerate(lines):draw.text((W/2,top+56*i),line,fill='#f0e2bc',font=font,anchor='mt')
    draw.text((W/2,top+56*len(lines)+6),credit,font=small,fill='#dfbd83',anchor='mt')
    for offset in (22,28):draw.rectangle((offset,offset,W-offset,H-offset),outline='#baaa86')
    return image.tobytes()
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ledger',type=Path);parser.add_argument('output',type=Path);parser.add_argument('--font')
    args=parser.parse_args()
    report=json.loads(args.ledger.read_text())
    if report.get('version')!=1 or report.get('film') not in FILMS or len(report.get('cards',[]))!=3:
        parser.error('Expected a version 1 ledger from one of the three films.')
    cards=report['cards']
    for i,card in enumerate(cards):
        if card.get('slot')!=i+1 or not isinstance(card.get('text'),str) or not 1<=len(card['text'])<=64 or not isinstance(card.get('credit'),str):
            parser.error('Invalid text or credit in card '+str(i+1))
    font=args.font or subprocess.check_output(['fc-match','-f','%{file}','Noto Serif CJK SC'],text=True)
    reel=FILMS[report['film']]
    encoder=['ffmpeg','-v','error','-y','-f','rawvideo','-s',f'{W}x{H}','-pix_fmt','rgb24','-r',str(FPS),'-i','-','-an','-c:v','libvpx-vp9','-threads','1','-deadline','realtime','-cpu-used','6','-crf','32','-b:v','0','-pix_fmt','yuv420p',str(args.output)]
    total=0
    with subprocess.Popen(encoder,stdin=subprocess.PIPE) as out:
        for i in range(4):
            loop=subprocess.check_output(['ffmpeg','-v','error','-i',str(ROOT/'assets'/f'{reel}-{i+1}.webm'),'-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'])
            frames=W*H*3
            assert len(loop)==6*frames
            for k in range(4*FPS):
                j=k%6;out.stdin.write(loop[j*frames:(j+1)*frames])
            total+=4
            if i<3:
                card=cards[i];secs=max(4,math.ceil(len(card['text'])/5));data=make_card(card['text'],card['credit'],font)
                for _ in range(secs*FPS):out.stdin.write(data)
                total+=secs
        out.stdin.close()
        if out.wait():raise SystemExit('Video encoder failed.')
    print(f'{args.output}: 7 segments, {total}s, {FPS} fps, silent VP9; three credits burned into intertitles.')
if __name__=='__main__':main()
