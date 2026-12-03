"""Build the teaching strip from decoded release frames, preserving each cut and its timing."""
import csv
import subprocess as sp
from PIL import Image,ImageDraw

# Tiny original numeral forms avoid dependencies on platform fonts.
DIGITS={
    '0':'111101101101111','1':'010110010010111','2':'111001111100111',
    '3':'111001111001111','4':'101101111001001','5':'111100111001111',
    '6':'111100111101111','7':'111001001010010','8':'111101111101111','9':'111101111001111',
    ':':'000010000010000','+':'000010111010000','-':'000000111000000'}
BG='#172c35'
INK='#f2debb'
GOLD='#edcc8c'
TEAL='#91bcb0'
RUST='#e49272'
W,H=976,216
TILE=(320,180)


def digits(draw,x,y,text,color,scale=2):
    for s in text:
        for i,v in enumerate(DIGITS[s]):
            if v=='1':
                a=x+(i%3)*scale;b=y+(i//3)*scale
                draw.rectangle((a,b,a+scale-1,b+scale-1),fill=color)
        x+=4*scale


def release_tiles(movie,indices):
    # FFmpeg handles release range and colour metadata before the common display shrink.
    w,h=TILE
    cmd=['ffmpeg','-v','error','-threads','1','-i',str(movie),'-map','0:v:0','-vf',
         f'scale={w}:{h}:flags=lanczos','-f','rawvideo','-pix_fmt','rgb24','-']
    proc=sp.Popen(cmd,stdout=sp.PIPE); size=w*h*3; keep={}
    try:
        for k in range(max(indices)+1):
            data=proc.stdout.read(size)
            if len(data)!=size:raise ValueError(f'release ends before frame {k}')
            if k in indices:keep[k]=Image.frombytes('RGB',TILE,data)
        while proc.stdout.read(size):pass
    finally:
        proc.stdout.close()
        if proc.wait():raise RuntimeError('failed to decode release for comparison')
    return keep


def make_comparison(out,shots,starts,faces,encode,tc):
    before=max(shots[i-1]['frames'] for i in faces)
    after=max(shots[i+1]['frames'] for i in faces)
    duration=before+32+after
    mapping=[]
    for k in range(duration):
        delta=k-before
        row=[]
        for i in faces:
            lower=-shots[i-1]['frames']
            upper=32+shots[i+1]['frames']
            row.append(starts[i]+delta if lower<=delta<upper else None)
        mapping.append(row)
    with (out/'film/compare-map.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['comparison_frame','first_source_frame','second_source_frame','third_source_frame'])
        writer.writerows([k,*values] for k,values in enumerate(mapping))
    tiles=release_tiles(out/'film/three-nods.mp4',{i for row in mapping for i in row if i is not None})
    def strip(k):
        im=Image.new('RGB',(W,H),BG);g=ImageDraw.Draw(im)
        phase_color=TEAL if k<before else GOLD if k<before+32 else RUST
        for c,source in enumerate(mapping[k]):
            x=4+c*326
            if source is None:
                g.rectangle((x,4,x+319,183),fill='#233c45')
                g.line((x+145,94,x+174,94),fill='#668282',width=2)
            else: im.paste(tiles[source],(x,4))
            digits(g,x+4,192,str(c+1),GOLD)
            digits(g,x+240,192,tc(source) if source is not None else '--:--+--',INK)
            g.rectangle((x+23,194,x+27,199),fill=phase_color if source is not None else '#51676a')
            g.line((x+33,197,x+224,197),fill='#496566',width=1)
            g.line((x+33,197,x+33+round(191*k/(duration-1)),197),fill=phase_color,width=2)
        return im
    encode(out/'film/three-cuts.mp4',(W,H),(strip(k) for k in range(duration)))
    still=Image.new('RGB',(W,H*3),BG)
    for row,k in enumerate((before-12,before+16,before+32+22)):still.paste(strip(k),(0,row*H))
    still.save(out/'film/comparison.jpg',quality=93)
