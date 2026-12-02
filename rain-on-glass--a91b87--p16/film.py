"""Render 'The Last Crossing' or recover an individual full-resolution frame."""
import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from rain import Pane, W, H, FPS, COUNT, CUTS, SEED
from scenery import wheel_events, world

SHOTS = ("First light", "The crossing", "Still water")
BOARD_FRAMES = (18, 117, 189, 64, 146, 241)
SAMPLE_RATE = 24000


@lru_cache(maxsize=96)
def lens(radius, stretch):
    r = radius/2
    ry = r*(1+stretch*.12)
    dx,dy=math.ceil(r+1),math.ceil(ry+1)
    yy,xx=np.mgrid[-dy:dy+1,-dx:dx+1]
    nx=xx/r
    ny=yy/ry
    # The upstream end of a sliding bead tapers while its leading edge swells.
    nx=nx/np.clip(1+.12*ny*stretch/3,.7,1.3)
    norm=np.sqrt(nx*nx+ny*ny)
    alpha=np.clip((1.0-norm)*r+0.5,0,1)[:,:,None]
    # A dark edge, back-lit lower rim, and a small reflection of the near window.
    rim=np.exp(-((norm-.77)/.18)**2)
    shade=1-.63*rim
    glint=78*np.exp(-((nx+.37)**2/.045+(ny+.51)**2/.025)) + 44*rim*np.clip(.4*nx+.7*ny,0,1)
    return dx,dy,nx,ny,alpha,shade[:,:,None],glint[:,:,None]


@lru_cache(maxsize=1)
def window():
    yy,xx=np.mgrid[:H,:W]
    n=np.random.default_rng(1612).normal(0,1.0,(H,W))
    vignette=1-.19*((xx-W/2)/(W/2))**2-.12*((yy-H/2)/(H/2))**2
    return vignette.astype('float32')[:,:,None], n.astype('float32')[:,:,None]


def render(pane):
    shot=int(pane.frame>=CUTS[0])+int(pane.frame>=CUTS[1])
    view=world(shot,pane.frame)
    sharp=np.asarray(view)
    # Mid-crossing, focus briefly reaches the train before returning to the pane.
    blur=(1.30, 2.65, .80)[shot]
    if shot == 1:
        blur=float(np.interp(pane.frame,[72,103,122,149,167,173],[2.65,2.65,.75,.75,2.65,2.65]))
    base=np.array(view.filter(ImageFilter.GaussianBlur(blur)),dtype=np.float32)
    # Residual liquid changes both the sharpness and the rim lighting of its channel.
    wet=Image.fromarray(np.uint8(np.clip(pane.film*3300,0,255))).resize((W,H),Image.Resampling.BILINEAR)
    film=np.asarray(wet.filter(ImageFilter.GaussianBlur(.68)),dtype=np.float32)/255
    fw=film[:,:,None]
    gx=np.gradient(film,axis=1)[:,:,None]
    base+=(sharp-base)*fw*.8 + gx*40 - fw*13
    for d in pane.drops:
        cx,cy=round(d.x),round(d.y)
        k=max(3,round(2.25*d.radius))
        dx,dy,nx,ny,alpha,shade,glint=lens(k,min(4,round(d.speed*.53)))
        x0,x1=max(0,cx-dx),min(W,cx+dx+1)
        y0,y1=max(0,cy-dy),min(H,cy+dy+1)
        a=np.s_[y0-cy+dy:y1-cy+dy,x0-cx+dx:x1-cx+dx]
        # A bead acts as a convex lens and sees a wider, inverted patch of the quay.
        ix=np.clip((cx-nx[a]*(27+k)).astype(int),0,W-1)
        iy=np.clip((H*.48+(cy-H*.48)*.32-ny[a]*(83+k)).astype(int),0,H-1)
        refracted=sharp[iy,ix]*shade[a]+glint[a]*np.array([.93,1,1.03])
        patch=base[y0:y1,x0:x1]
        patch+=(refracted-patch)*alpha[a]
    vignette,grain=window()
    im=Image.fromarray(np.uint8(np.clip(base*vignette+grain,0,255)))
    draw=ImageDraw.Draw(im)
    # Interior frame, bevelled brass seal and wind-worn sill.
    edge=(12,8,15)[shot]
    draw.polygon([(0,0),(edge,0),(edge-5,H),(0,H)],(23,33,39))
    draw.line((edge,0,edge-5,H),fill=(114,101,82),width=2)
    draw.line((0,H-4,W,H-7),fill=(29,42,45),width=5)
    return im


def soundtrack(pane,path):
    rate=SAMPLE_RATE
    duration=COUNT/FPS
    t=np.arange(round(duration*rate))/rate
    audio=np.zeros((len(t),2))
    rng=np.random.default_rng(pane.frame+int(pane.inflow*1000))
    # Local noise bands: each channel receives fine rain and distant rail rumble.
    for ch in range(2):
        noise=rng.normal(0,1,len(t))
        airy=noise-np.roll(noise,1)
        env=np.interp(t,[0,2.8,3.6,6.7,7.3,9,10.5],[.18,.27,.8,1,.25,.1,.04])
        audio[:,ch]+=.023*airy*env
        train=np.sin(2*np.pi*(40*t+2*np.sin(t))+.12*ch)+.34*np.sin(2*np.pi*78*t)
        audio[:,ch]+=.049*train*np.exp(-((t-5.5)/2.1)**2)
    for frame,x,mass in pane.hits:
        start=int((frame+rng.uniform(0,.8))*rate/FPS)
        n=min(int(.064*rate),len(t)-start)
        u=np.arange(n)/rate
        freq=1050+950/(mass+.55)
        click=np.exp(-u*(95+mass*2))*(np.sin(2*np.pi*(freq*u-2050*u*u))+.16*rng.normal(0,1,n))
        pan=np.clip(x/W,.08,.92)
        audio[start:start+n]+=(click*(.046+.012*mass))[:,None]*np.sqrt([1-pan,pan])
    # Double-wheel clacks follow the draw positions of three passenger cars.
    # Each rail joint has its own pan and a short, differently pitched ring.
    for frame,pan,car in wheel_events():
        start=round(frame/FPS*rate)
        n=min(round(.13*rate),len(t)-start)
        if n<=0: continue
        u=np.arange(n)/rate
        thud=np.exp(-42*u)*np.sin(2*np.pi*(138*u-130*u*u))
        ring=np.exp(-71*u)*np.sin(2*np.pi*(580+210*pan)*u)
        attack=np.minimum(1,u/.001)
        pulse=.092*(1-car*.065)*attack*(thud+.48*ring)
        audio[start:start+n]+=pulse[:,None]*np.sqrt([1-pan,pan])
    # A pair of distant signal-bell partials links the last carriage to the quiet.
    for start,hz in ((6.65,444),(7.24,333)):
        u=np.maximum(t-start,0)
        bell=(t>=start)*np.exp(-u*1.38)*(np.sin(2*np.pi*hz*u)+.35*np.sin(2*np.pi*hz*2.69*u))
        audio+=bell[:,None]*np.array([.029,.041])
    fade=np.minimum(1,np.minimum(t/.25,(duration-t)/.55))
    pcm=np.int16(np.clip(audio*fade[:,None],-1,1)*32767)
    with wave.open(str(path),'wb') as w:
        w.setparams((2,2,rate,0,'NONE','not compressed'))
        w.writeframes(pcm.astype('<i2').tobytes())


def require_distinct(first, second):
    a, b = first.resolve(), second.resolve()
    if (a == b or a in b.parents or b in a.parents
            or (a.exists() and b.exists() and a.samefile(b))):
        raise ValueError("outputs and input must name distinct files")


def make_movie(seed,path,ledger):
    if ledger is not None:
        require_distinct(path, ledger)
        if ledger.is_dir():
            raise ValueError("ledger path names a directory")
        ledger.parent.mkdir(parents=True, exist_ok=True)
    if path.is_dir():
        raise ValueError("movie path names a directory")
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        temp=Path(tmp)
        # Encode to a temporary path so an interrupted run preserves existing output.
        cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24',
             '-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','-','-an','-c:v','libx264',
             '-threads','2','-preset','fast','-crf','19','-pix_fmt','yuv420p',str(temp/'video.mp4')]
        p=Pane(seed)
        rows=[]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
            try:
                for _ in range(COUNT):
                    p.step()
                    enc.stdin.write(render(p).tobytes())
                    rows.append(p.ledger())
            finally:
                enc.stdin.close()
            if enc.wait():
                raise RuntimeError("FFmpeg video encoding failed")
        soundtrack(p,temp/'audio.wav')
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(temp/'video.mp4'),'-i',str(temp/'audio.wav'),
                        '-c:v','copy','-c:a','aac','-b:a','112k','-movflags','+faststart',
                        str(temp/'film.mp4')],check=True)
        if ledger is not None:
            with tempfile.TemporaryDirectory(dir=ledger.parent) as staging:
                report = Path(staging)/'report.json'
                report.write_text(json.dumps(dict(seed=seed,fps=FPS,frames=rows),indent=1)+'\n')
                report.replace(ledger)
        (temp/'film.mp4').replace(path)


def board(path, output):
    require_distinct(path, output)
    # The sheet deliberately uses the finished, decoded H.264 video.
    tile_w,tile_h=400,180
    sheet=Image.new('RGB',(3*tile_w+32,2*(tile_h+28)+46),(22,34,39))
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.load_default(size=14)
    draw.text((8,9),'THE LAST CROSSING    /    DECODED FRAMES',font=font,fill=(232,211,174))
    for i,frame in enumerate(BOARD_FRAMES):
        raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-vf',
             f'select=eq(n\\,{frame}),scale={tile_w}:{tile_h}','-frames:v','1',
             '-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'])
        tile=Image.frombytes('RGB',(tile_w,tile_h),raw)
        x=8+(i%3)*(tile_w+8); y=35+(i//3)*(tile_h+28)
        sheet.paste(tile,(x,y))
        draw.text((x,y+tile_h+4),f'{frame/FPS:05.2f} s     {SHOTS[i%3]}',font=font,fill=(229,209,175))
    output.parent.mkdir(parents=True,exist_ok=True)
    sheet.save(output)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='action',required=True)
    movie=commands.add_parser('movie'); movie.add_argument('path',type=Path); movie.add_argument('--ledger',type=Path)
    frame=commands.add_parser('frame'); frame.add_argument('number',type=int); frame.add_argument('path',type=Path)
    for cmd in (movie,frame): cmd.add_argument('--seed',type=int,default=SEED)
    contact=commands.add_parser('board'); contact.add_argument('path',type=Path); contact.add_argument('output',type=Path)
    args=parser.parse_args()
    if args.action=='movie':
        try:
            make_movie(args.seed,args.path,args.ledger)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
    elif args.action=='board':
        try:
            board(args.path,args.output)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
    else:
        if not 0<=args.number<COUNT: parser.error(f'frame must be between 0 and {COUNT-1}')
        pane=Pane(args.seed)
        for _ in range(args.number+1): pane.step()
        args.path.parent.mkdir(parents=True,exist_ok=True)
        render(pane).save(args.path)


if __name__=='__main__':
    main()
