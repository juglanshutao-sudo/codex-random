"""Regenerate Second Light, an original cut-paper animation and score."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W,H,FPS,SECONDS=640,360,24,22
NAVY='#132c38'; INK='#132630'; WATER='#315461'; FOAM='#b4c4b1'
CORAL='#e67d58'; GOLD='#f2c768'; PAPER='#f1dec0'; DUSK='#656c70'
FONTS=Path('/usr/share/fonts/truetype/dejavu')
TITLE=ImageFont.truetype(str(FONTS/'DejaVuSerif.ttf'),59)
SERIF=ImageFont.truetype(str(FONTS/'DejaVuSerif-Italic.ttf'),21)
RNG=np.random.default_rng(930)
DUST=[(int(x),int(y),int(v)) for x,y,v in zip(RNG.integers(10,630,1300),RNG.integers(10,350,1300),RNG.integers(0,3,1300))]
STARS=[(int(x),int(y),float(z)) for x,y,z in zip(RNG.integers(18,622,65),RNG.integers(20,183,65),RNG.random(65))]
VOICES=[
    ('title','Second Light. A paper boat approaches a dark lighthouse.',0,102,'inline'),
    ('beam','The lantern opens. A gold beam finds a torn red sail.',212,258,'extend'),
    ('reply','A tiny lamp glows in the fold of the boat.',258,258,'extend'),
    ('depart','Two lights shine across the water as the boat sails on.',394,517,'inline'),
]


def sea(draw,t,y,scale):
    draw.rectangle((0,y,W,H),fill=WATER)
    for row in range(5):
        baseline=y+row*22*scale
        pts=[]
        for x in range(-5,W+10,4):
            wave_y=baseline+math.sin(x/(25*scale)+t*1.15+row*.94)*(2.5+row*.7)*scale
            pts.append((x,wave_y))
        draw.line(pts,fill=('#96b0a6','#587d80','#628787','#415d63','#90a59a')[row],width=2)
        for x in range(-15+row*9, W, 104):
            k=int(6*math.sin(t+row))
            draw.line((x+k,baseline+9,x+15+k,baseline+8),fill='#789594',width=1)


def tower(d,x,y,s,lit):
    def poly(points, color):
        d.polygon([(x+u*s,y+v*s) for u,v in points],fill=color)
    poly([(-69,1),(-43,-11),(-15,-14),(20,-9),(42,-8),(62,0)],INK)
    poly([(-23,-5),(-14,-96),(14,-96),(22,-5)],PAPER)
    poly([(7,-96),(14,-96),(22,-5),(12,-5)],'#baa895')
    for yy in (-39,-71):
        poly([(-18,yy+6),(18,yy-5),(17,yy-16),(-16,yy-4)],CORAL)
    poly([(-19,-94),(-19,-101),(19,-101),(19,-94)],INK)
    poly([(-13,-101),(-13,-122),(13,-122),(13,-101)],GOLD if lit else '#4a5a5c')
    for u in [-14,-5,5,14]:
        d.line((x+u*s,y-122*s,x+u*s,y-101*s),fill=INK,width=max(1,round(2*s)))
    poly([(-23,-121),(0,-140),(23,-121)],CORAL)
    d.line((x,y-139*s,x,y-149*s),fill=PAPER,width=max(1,round(s)))
    poly([(-4,-5),(-4,-19),(3,-19),(3,-5)],INK)


def boat(d,x,y,s,light,t):
    def p(xy,color):
        d.polygon([(x+a*s,y+b*s) for a,b in xy],fill=color)
    p([(-45,-5),(17,-8),(45,-12),(25,6),(-28,9)],PAPER)
    p([(-45,-5),(-4,0),(25,6),(-28,9)],'#baa791')
    p([(-4,0),(17,-8),(45,-12)],'#e7cc9b')
    d.line((x-5*s,y-5*s,x-5*s,y-54*s),fill=PAPER,width=max(1,round(1.5*s)))
    p([(-7,-51),(-8,-11),(-34,-8)],CORAL)
    p([(-3,-48),(20,-23),(12,-21),(20,-18),(4,-12),(-2,-10)],'#cb634f')
    if light:
        lx,ly=x+10*s,y-9*s
        k=s*(2.4+.35*math.cos(t*3))
        d.ellipse((lx-k,ly-k,lx+k,ly+k),fill=GOLD)
        for dx,dy in [(0,-5),(5,-3),(-4,-3)]:
            d.line((lx+dx*s,ly+dy*s,lx+dx*1.4*s,ly+dy*1.4*s),fill=GOLD,width=max(1,round(s)))


def background(t,sky):
    im=Image.new('RGB',(W,H),sky)
    d=ImageDraw.Draw(im)
    # The fixed pinholes and deckle marks belong to the same paper stock in each shot.
    for x,y,z in STARS:
        size=2 if z>.9 else 1
        d.ellipse((x,y,x+size,y+size),fill='#9fa79a' if z>.6 else '#6c7e7e')
    return im,d


def frame(i):
    t=i/FPS
    if t<5:
        im,d=background(t,NAVY)
        # Engraved orbit around the title's distant moon.
        for r in (28,34,41):
            d.arc((527-r,75-r,527+r,75+r),194,336,fill='#83938a',width=1)
        d.ellipse((516,64,538,86),fill=GOLD)
        sea(d,t,256,1)
        tower(d,470,253,1.0,False)
        boat(d,75+t*7,264+2*math.sin(t),.70,False,t)
        d.text((35,54),'Second',font=TITLE,fill=PAPER,stroke_width=0)
        d.text((95,111),'Light',font=TITLE,fill=PAPER)
        d.line((39,191,279,191),fill=CORAL,width=2)
    elif t<8.833:
        im,d=background(t,'#233d47')
        sea(d,t,241,1)
        tower(d,486,240,1.55,False)
        boat(d,125+(t-5)*20,255+3*math.sin(t*1.6),1.15,False,t)
        if 6<=t<=7.75:
            f=(t-6)/1.75
            for r in [int(10+f*34),int(20+f*34)]:
                d.arc((486-r,67-r,486+r,67+r),225,315,fill=FOAM,width=1)
    elif 10.5<=t<12.65:
        # Cut in on the fold. Its light sits above the lower caption/controller region.
        im,d=background(t,'#243a44')
        sea(d,t,219,1.6)
        cx,cy=324,108
        d.polygon([(-52,102),(201,78),(355,142),(672,55),(532,197),(96,225)],fill=PAPER)
        d.polygon([(-52,102),(201,78),(355,142),(96,225)],fill='#c8aa88')
        d.polygon([(201,78),(299,4),(355,142)],fill=CORAL)
        d.polygon([(311,0),(425,84),(390,74),(407,94),(355,130)],fill='#b96751')
        d.line((307,10,352,136),fill=NAVY,width=4)
        d.polygon([(281,124),(352,138),(415,118),(359,150)],fill='#876851')
        d.arc((cx-11,cy-20,cx+11,cy+5),180,360,fill=INK,width=3)
        d.rounded_rectangle((cx-13,cy-9,cx+13,cy+15),radius=4,fill=INK)
        d.rounded_rectangle((cx-8,cy-6,cx+8,cy+10),radius=2,fill=GOLD)
        d.line((cx,cy-5,cx,cy+9),fill='#fff0bd',width=4)
        for dx,dy in [(-28,-12),(-20,-24),(12,-27),(25,-17),(31,-2)]:
            d.line((cx+dx*.72,cy+dy*.72,cx+dx,cy+dy),fill=GOLD,width=3)
    elif t<15.5:
        im,d=background(t,'#283a43')
        sea(d,t,245,1.12)
        # A triangular block of warm paper crosses the frame, catching the sail.
        lamp=(557,97)
        d.polygon([lamp,(62,196),(84,268)],fill='#c9a665')
        for offset in (0,4,8):
            d.line((lamp[0],lamp[1],76,218+offset),fill='#ddbc7a',width=1)
        tower(d,557,243,1.30,True)
        boat(d,188+(t-8.833)*4,251+2*math.sin(t),1.9,t>=10.50,t)
    else:
        im,d=background(t,'#374954')
        d.ellipse((502,62,523,83),fill='#deba77')
        sea(d,t,246,1)
        d.polygon([(115,147),(479,210),(489,228)],fill='#a59465')
        tower(d,115,245,.87,True)
        boat(d,305+(t-15.5)*27,237+3*math.sin(t*1.3),.87,True,t)
        # A pair of distant birds continues out towards the boat.
        for j in range(2):
            x=330+int(7*t)+j*16;y=125+j*7
            d.line((x-5,y-2,x,y,x+4,y-3),fill=PAPER,width=1)
    for x,y,v in DUST:
        if v==0:
            c=im.getpixel((x,y))
            d.point((x,y),fill=tuple(max(0,k-17) for k in c))
    d.rectangle((6,6,W-7,H-7),outline='#85928a',width=1)
    return im


def speech(work,stem,text,voice):
    txt=work/(stem+'.txt')
    txt.write_text(text)
    # The filter receives a fixed local filename; the text never enters a filter expression.
    raw=subprocess.check_output(['ffmpeg','-v','error','-f','lavfi','-i',
        f'flite=textfile={txt.name}:voice={voice}','-ar','24000','-ac','1','-f','f32le','-'],cwd=work)
    data=np.frombuffer(raw,'<f4')
    loud=np.flatnonzero(np.abs(data)>.007)
    data=data[max(0,loud[0]-600):min(len(data),loud[-1]+1200)]
    fade=min(100,len(data)//2)
    data=data.copy()
    data[:fade]*=np.linspace(0,1,fade);data[-fade:]*=np.linspace(1,0,fade)
    return data*.74/np.max(np.abs(data))


def wav(path, audio, rate=24000):
    channels=1 if audio.ndim==1 else audio.shape[1]
    with wave.open(str(path),'wb') as f:
        f.setparams((channels,2,rate,0,'NONE','not compressed'))
        f.writeframes(np.rint(audio*32767).astype('<i2').tobytes())


def make(out):
    out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(prefix='margin-choir-film-') as tmp:
        work=Path(tmp)
        cues=[]
        for ident,txt,a,b,mode in VOICES:
            audio=speech(work,ident,txt,'slt')
            wav(out/(ident+'.wav'),audio)
            cues.append(dict(id=ident,text=txt,start_frame=a,end_frame=b,mode=mode,clip=ident+'.wav'))
            print(ident,round(len(audio)/24000,3),'seconds')
        # Stereo sea and a plucked three-note motif, generated note by note.
        rate=24000
        t=np.arange(SECONDS*rate)/rate
        score=np.zeros((len(t),2))
        noise=np.random.default_rng(380).normal(0,.011,(len(t),2))
        for c in range(2):
            score[:,c]=np.convolve(noise[:,c],np.ones(13)/13,mode='same')*(1+.56*np.sin(.91*t+c))
        for at,pitch in [(0,146.83),(1.3,220),(3.8,293.66),(5.3,164.81),(8.7,220),(10.1,293.66),
                         (15.8,174.61),(17.5,220),(19.5,293.66),(20.1,440)]:
            u=np.maximum(t-at,0)
            note=(1-np.exp(-u*16))*np.exp(-u*1.35)*np.sin(2*np.pi*pitch*u)
            score += note[:,None]*np.array([.059,.046])
        for at,pitch in [(6.05,740),(6.52,1110)]:
            u=np.maximum(t-at,0)
            chime=(1-np.exp(-u*140))*np.exp(-u*3.7)*(np.sin(2*np.pi*pitch*u)+.27*np.sin(2*np.pi*pitch*2.34*u))
            score+=chime[:,None]*np.array([.11,.23])
        radio=speech(work,'radio','We see you.','rms')
        j=round(13*rate)
        score[j:j+len(radio)]+=radio[:,None]*np.array([.78,.65])
        score[-rate:]*=np.linspace(1,0,rate)[:,None]
        wav(work/'score.wav',score)
        args=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
              '-r',str(FPS),'-i','pipe:0','-i',str(work/'score.wav'),'-pix_fmt','yuv420p',
              '-c:v','libx264','-threads','2','-crf','16','-c:a','aac','-b:a','160k','-movflags','+faststart',str(out/'second-light.mp4')]
        with subprocess.Popen(args,stdin=subprocess.PIPE) as movie:
            for i in range(FPS*SECONDS):
                movie.stdin.write(frame(i).tobytes())
            movie.stdin.close()
            if movie.wait():
                raise RuntimeError('source encoding failed')
        # Captions protect original audible events. The radio is a different speaker.
        radio_end=13+len(radio)/rate
        (out/'source.vtt').write_text('WEBVTT\n\nbell\n00:00:06.000 --> 00:00:07.750\n[Two notes from the lighthouse bell]\n\nradio\n00:00:13.000 --> 00:00:%06.3f\n[Boat radio] We see you.\n'%radio_end)
        (out/'edition.json').write_text(json.dumps(dict(schema=1,language='eng',video='second-light.mp4',captions='source.vtt',
                                                       protected=[[312,352]],cues=cues),indent=2)+'\n')
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',required=True,type=Path,help='new sample directory')
    a=p.parse_args()
    if a.out.exists():
        p.error('choose a new output path')
    make(a.out.resolve())
