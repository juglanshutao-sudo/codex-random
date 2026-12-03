#!/usr/bin/python3
"""Build the standalone movie, an editorial comparison, source drawings and cue sheet."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import hashlib
import json
import subprocess as sp
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import artwork as art
from raster import frame

ROOT=Path(__file__).resolve().parents[1]
FPS=16
NOD=32
SAMPLE_RATE=24000
FF=['ffmpeg','-hide_banner','-loglevel','error','-y']
DRAWINGS={name:getattr(art,name) for name in ('establish','crate_detail','portrait','freight_pass','flower_detail','bouquet_pass','chair_detail','reverse','close')}


def read_edit(path):
    shots=json.loads(path.read_text())
    if not isinstance(shots,list) or not shots:
        raise ValueError('the edit must contain shots')
    ids=set()
    for s in shots:
        if not isinstance(s,dict) or not {'id','drawing','frames','label'}<=s.keys():
            raise ValueError('incomplete shot record')
        if not isinstance(s['id'],str) or not s['id'].isascii() or not s['id'].replace('-','').isalnum() or s['id'] in ids:
            raise ValueError('shot ids must be unique ASCII words')
        ids.add(s['id'])
        if s['drawing'] not in DRAWINGS or type(s['frames']) is not int or not 2<=s['frames']<=1600:
            raise ValueError('unknown drawing or invalid shot length')
    faces=[i for i,s in enumerate(shots) if s['drawing']=='portrait']
    if len(faces)!=3 or any(i==0 or i==len(shots)-1 or shots[i]['frames']!=NOD for i in faces):
        raise ValueError('three 32-frame interior portrait shots required')
    return shots


def encode(path,size,images):
    cmd=FF+['-f','rawvideo','-pixel_format','rgb24','-video_size',f'{size[0]}x{size[1]}','-framerate',str(FPS),'-i','pipe:0',
            '-an','-c:v','libx264','-pix_fmt','yuv420p','-threads','2','-preset','fast','-crf','19','-movflags','+faststart',str(path)]
    proc=sp.Popen(cmd,stdin=sp.PIPE)
    try:
        for im in images: proc.stdin.write(im.tobytes())
    finally:
        proc.stdin.close()
        if proc.wait(): raise RuntimeError('encoder failed')


def tc(n):
    return f'{n//(60*FPS):02}:{n//FPS%60:02}+{n%FPS:02}'


def sound(shots,path):
    # One quiet layer of lift machinery. Accent times follow each shot's local edit.
    sr=SAMPLE_RATE
    n=sum(s['frames'] for s in shots)*sr//FPS
    a=np.zeros(n)
    rng=np.random.default_rng(39)
    def impact(start,duration,freq,gain,texture=0):
        at=round(start*sr)
        count=min(round(duration*sr),n-at)
        if count<=0:return
        tt=np.arange(count)/sr
        v=np.sin(2*np.pi*freq*tt)+texture*rng.normal(size=count)
        a[at:at+count]+=gain*v*(1-np.exp(-tt*180))*np.exp(-tt/(duration/5))
    cursor=0
    for shot in shots:
        start=cursor/FPS
        dur=shot['frames']/FPS
        draw=shot['drawing']
        if draw=='establish':
            impact(start+dur*.34,.9,635,.12);impact(start+dur*.34,.68,974,.04)
        if draw=='crate_detail':
            for f in (.20,.63):impact(start+dur*f,.13,180,.10,.6)
        if draw=='freight_pass':
            for f in (.22,.33,.42,.56,.65,.77):impact(start+dur*f,.16,76,.08,.63)
        if draw=='flower_detail':
            impact(start+dur*.45,.5,120,.018,2)
        if draw=='chair_detail':
            impact(start+dur*.74,.30,110,.12,.8)
        if draw=='reverse':
            for f in (.16,.26,.36,.46,.56):impact(start+dur*f,.14,360,.082,.65)
            impact(start+dur*.86,.32,108,.095,.5)
        if draw=='close':impact(start+dur*.76,.42,64,.15,.37)
        cursor+=shot['frames']
    tt=np.arange(n)/sr
    a+=(np.sin(2*np.pi*48*tt)+.3*np.sin(2*np.pi*96*tt))*.022
    a*=np.minimum(1,np.minimum(tt/.25,(tt[-1]-tt)/.45))
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,sr,0,'NONE','not compressed'))
        f.writeframes(np.clip(a*32768,-32768,32767).astype('<i2').tobytes())


def make(out,edit):
    shots=read_edit(edit)
    for name in ('film','art','evidence/v1'): (out/name).mkdir(exist_ok=True,parents=True)
    faces=[i for i,s in enumerate(shots) if s['drawing']=='portrait']
    def draw(i,k):
        s=shots[i]
        return DRAWINGS[s['drawing']](k/(s['frames']-1))
    starts=[]; n=0
    cues=['|镜次|画面|入点|出点（不含）|帧数|','|---|---|---|---|---:|']
    with TemporaryDirectory(dir=out) as temp:
        tmp=Path(temp); cache={}; files=[]
        for i,s in enumerate(shots):
            starts.append(n)
            cues.append(f"|{s['id']}|{s['label']}|{tc(n)}|{tc(n+s['frames'])}|{s['frames']}|")
            n+=s['frames']
            key=(s['drawing'],s['frames'])
            if key not in cache:
                idx=s['frames']//2
                (out/'art'/f"{s['drawing']}.svg").write_text(art.svg(draw(i,idx)))
                clip=tmp/f"s{i:02}.mp4"
                encode(clip,(800,450),(frame(draw(i,k)) for k in range(s['frames'])))
                cache[key]=clip
            files.append(cache[key])
        concat=tmp/'edit.txt'
        concat.write_text(''.join(f"file '{f.name}'\n" for f in files))
        snd=tmp/'room.wav';sound(shots,snd)
        sp.run(FF+['-f','concat','-safe','0','-i',str(concat),'-i',str(snd),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','64k','-movflags','+faststart',str(out/'film/three-nods.mp4')],check=True)
    (out/'film/cut-list.md').write_text('# 剪接表\n\n16 fps，时间写作 分:秒+帧。第一帧为 00:00+00。\n\n'+'\n'.join(cues)+'\n')
    # Columns always share the nod phase. Every panel shows the actual adjacent cut.
    def panel(i,k):
        if k<24:
            j,local=i-1,max(0,shots[i-1]['frames']-24+k)
        elif k<56:j,local=i,k-24
        else:j,local=i+1,min(k-56,shots[i+1]['frames']-1)
        return frame(draw(j,local)).resize((320,180),Image.Resampling.LANCZOS)
    def comparison(k):
        im=Image.new('RGB',(976,196),art.INK)
        for col,i in enumerate(faces):im.paste(panel(i,k),(4+col*326,8))
        return im
    encode(out/'film/three-cuts.mp4',(976,196),(comparison(k) for k in range(80)))
    sheet=Image.new('RGB',(976,602),art.INK)
    for row,k in enumerate((18,42,76)):sheet.paste(comparison(k),(0,row*198))
    sheet.save(out/'film/comparison.jpg',quality=90)
    # Source gallery uses characteristic frames of every setup, including a late reveal.
    sheet=Image.new('RGB',(960,540),art.INK)
    order=['establish','crate_detail','portrait','freight_pass','flower_detail','bouquet_pass','chair_detail','reverse','close']
    for i,kind in enumerate(order):
        phase={'close':.88,'reverse':.81,'establish':.85}.get(kind,.51)
        sheet.paste(frame(DRAWINGS[kind](phase)).resize((320,180),Image.Resampling.LANCZOS),(i%3*320,i//3*180))
    sheet.save(out/'art/storyboard.jpg',quality=92)
    print(f"{n} frames, {n/FPS:.2f} seconds. Wrote {out/'film/three-nods.mp4'}")


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT)
    p.add_argument('--edit',type=Path,default=ROOT/'edit.json')
    args=p.parse_args()
    try:make(args.out.resolve(),args.edit)
    except (OSError,ValueError,sp.SubprocessError) as e:p.exit(2,f'render: {e}\n')
