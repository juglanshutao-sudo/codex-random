"""Render complete film or one independent shot and derive prints from the delivery codec."""
import argparse
import io
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

from pictures import W,H,frame
from sound import synthesize
from motion import WINDOWS, window

ROOT=Path(__file__).resolve().parent
STAGES={'bank':'spring','shelter':'spring','ride':'summer','leave':'autumn','wait':'winter','return':'winter'}


def read_score(path):
    score=json.loads(path.read_text())
    fps=score['fps']
    if type(fps) is not int or not 8<=fps<=60:
        raise ValueError('fps must be an integer from 8 to 60')
    seen=set()
    for s in score['shots']:
        if s['id'] in seen or s['id'] not in STAGES:
            raise ValueError('unknown or duplicate shot id')
        seen.add(s['id'])
        if s['season'] != STAGES[s['id']]:
            raise ValueError('shot season must match its artwork')
        duration=s['seconds']
        if not .25<=duration<=60 or abs(round(duration*fps)-duration*fps)>1e-6:
            raise ValueError('duration must be 0.25–60 s and land on a frame boundary')
        if not 0<=s['truck']<=120:
            raise ValueError('truck must be between 0 and 120 camera pixels')
        if s['id'] in WINDOWS:
            takeoff,landing=window(s)
            if not 0<=takeoff<landing<=1:
                raise ValueError('airborne fractions must increase between 0 and 1')
        for onset,note in s['notes']:
            if not 0<=onset<duration or type(note) is not int or not 0<=note<=127:
                raise ValueError('note onset or pitch out of range')
        if any(not 0<=value<duration for value in s['calls']):
            raise ValueError('bird call outside shot')
    if not seen:
        raise ValueError('empty shot list')
    return score


def render(shots,fps,out):
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as scratch:
        wav=Path(scratch)/'original.wav'
        mp4=Path(scratch)/'film.mp4'
        synthesize(shots,wav,fps)
        cmd=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','pipe:0','-i',str(wav),'-c:v','libx264','-threads','2','-preset','veryfast','-crf','22','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',str(mp4)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
            for shot in shots:
                for i in range(round(shot['seconds']*fps)):
                    encoder.stdin.write(frame(shot,i/fps).tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise ValueError('FFmpeg encoding failed')
        os.replace(mp4,out)


def grab(movie,time):
    data=subprocess.check_output(['ffmpeg','-v','error','-ss',str(time),'-i',str(movie),'-frames:v','1','-threads','1','-c:v','png','-f','image2pipe','-'])
    return Image.open(io.BytesIO(data)).convert('RGB')


def contact(shots,movie,dest):
    dest.parent.mkdir(parents=True,exist_ok=True)
    w,h=360,203
    cols=min(3,len(shots))
    rows=math.ceil(len(shots)/cols)
    sheet=Image.new('RGB',(cols*(w+16)+16,rows*(h+56)+26),'#e8e1d1')
    d=ImageDraw.Draw(sheet)
    label=ImageFont.load_default(size=16)
    offset=0
    for i,shot in enumerate(shots):
        x=16+(i%cols)*(w+16)
        y=16+(i//cols)*(h+56)
        instant=offset+shot['seconds']*({'leave':.64,'return':.8}.get(shot['id'],.52))
        shotframe=grab(movie,round(instant,3))
        sheet.paste(shotframe.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        d.text((x,y+h+7),f"{i+1:02d}   {shot['id'].upper()}   /   {shot['season'].upper()}",font=label,fill='#343b36')
        d.text((x+w,y+h+7),f'{instant:05.2f} s',anchor='ra',font=label,fill='#686958')
        offset+=shot['seconds']
    sheet.save(dest,quality=93)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--score',type=Path,default=ROOT/'score.json')
    cli.add_argument('--shot',choices=STAGES)
    cli.add_argument('--output',type=Path)
    cli.add_argument('--sheet',type=Path)
    cli.add_argument('--sheet-only',action='store_true',help='use existing encoded output')
    a=cli.parse_args()
    try:
        score=read_score(a.score)
        shots=[s for s in score['shots'] if not a.shot or s['id']==a.shot]
        if not shots: raise ValueError('requested shot absent from score')
        out=a.output or ROOT/'film'/((a.shot or 'under-one-red-roof')+'.mp4')
        if not a.sheet_only: render(shots,score['fps'],out)
        if a.sheet or not a.shot: contact(shots,out,a.sheet or ROOT/'film/contact-sheet.jpg')
    except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError) as error:
        cli.exit(2,f'render: {error}\n')


if __name__=='__main__':
    main()
