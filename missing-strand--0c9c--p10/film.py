"""Print an audio-derived, moving chapter score as a standard MP4."""
import argparse, csv, json, subprocess, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
W,H,FPS = 960,540,25
PAPER, INK, RULE = '#f0ebe1','#151e20','#41504e'
FONTS = Path('/usr/share/fonts/truetype/dejavu')
def font(size, serif=False):
    return ImageFont.truetype(str(FONTS/('DejaVuSerif.ttf' if serif else 'DejaVuSans.ttf')),size)
F = {k:font(v,k=='title') for k,v in dict(title=51,body=18,small=14,tiny=12,number=22).items()}

def read(path):
    with wave.open(str(path),'rb') as w:
        return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)/32768,w.getframerate()

def spectral(samples, sr, width, height, accent):
    window = 1024
    padded = np.pad(samples,(window//2,window//2))
    center = np.linspace(0,len(samples)-1,width).astype(int)
    frames = padded[center[:,None]+np.arange(window)]
    mag = np.abs(np.fft.rfft(frames*np.hanning(window),axis=1))/(window/4)
    freqs = np.geomspace(4000,90,height)
    bins = np.clip(freqs*window/sr,0,window/2-.001)
    k = bins.astype(int); frac=bins-k
    db=20*np.log10(np.maximum((mag[:,k]*(1-frac)+mag[:,k+1]*frac).T,1e-7))
    level = np.clip((db+66)/50,0,1)
    points = [np.array([21,30,32]),np.array([52,63,68]),np.array(accent),np.array([254,245,218])]
    pixels=np.stack([np.interp(level,[0,.31,.77,1],[p[j] for p in points]) for j in range(3)],axis=2)
    return Image.fromarray(pixels.astype('uint8'))

def text(d,xy,s,f='small',color=PAPER,anchor='la'):
    d.text(xy,s,font=F[f],fill=color,anchor=anchor)
def chapter_plate(i,c,rows,signal,sr,seconds):
    img=Image.new('RGB',(W,H),INK); d=ImageDraw.Draw(img)
    accent=c['color']
    x0,x1=100,912
    def x(s): return round(x0+(x1-x0)*s/seconds)
    text(d,(48,25),'MISSING STRAND  /  THREE STUDIES FOR A VANISHING LINE','small','#bccbc2')
    text(d,(48,72),c['name'],'title')
    text(d,(50,143),c['caption'],'body',accent)
    text(d,(910,30),f"PLATE   {i+1} / 3",'small','#bccbc2','ra')
    d.line((48,184,912,184),fill=RULE)
    text(d,(48,195),'MIXED SOUND   /   SPECTRUM','tiny','#bdc9bf')
    accent_rgb=tuple(bytes.fromhex(accent.lstrip('#')))
    img.paste(spectral(signal,sr,x1-x0+1,162,accent_rgb),(x0,219))
    for hz in [125,250,500,1000,2000,4000]:
        y=round(219+161*np.log(4000/hz)/np.log(4000/90))
        text(d,(87,y),f'{hz//1000}k' if hz>=1000 else str(hz),'tiny','#c4cabe','rm')
        d.line((93,y,99,y),fill=RULE)
    d.line((x0,381,x1,381),fill=RULE)
    for s in range(0,seconds+1,2):
        d.line((x(s),382,x(s),387),fill=RULE)
        text(d,(x(s),391),f'{i*seconds+s:02}s','tiny','#b9c5bd','ma')
    for y,name in [(435,'Target'),(461,'Mask')]:
        text(d,(48,y),name,'tiny',PAPER,'lm')
        d.line((100,y,912,y),fill=RULE)
    # RMS per time column includes authored breaths and chapter fades.
    def level_curve(samples, color, y):
        for k,seg in enumerate(np.array_split(samples,x1-x0+1)):
            gain=np.sqrt(np.mean(seg**2))
            if gain>.0001:
                h=max(1,round(min(.19,gain)*53))
                d.line((x0+k,y-h,x0+k,y+h),fill=color)
    return img, level_curve

def build(folder,poster):
    score=json.loads((ROOT/'score.json').read_text())
    seconds=score['chapter_seconds']
    with (folder/'events.csv').open() as f: events=list(csv.DictReader(f))
    mix,sr=read(folder/'01-missing-strand.wav')
    cut,_=read(folder/'03-silent-gaps.wav')
    mask,_=read(folder/'04-mask.wav')
    args=['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}',
          '-framerate',str(FPS),'-i','pipe:0','-i',str(folder/'01-missing-strand.wav'),
          '-map','0:v','-map','1:a','-c:v','libx264','-threads','2','-crf','20','-preset','veryfast',
          '-c:a','aac','-b:a','128k','-pix_fmt','yuv420p','-movflags','+faststart',str(folder/'moving-score.mp4')]
    proc=subprocess.Popen(args,stdin=subprocess.PIPE)
    for i,c in enumerate(score['chapters']):
        zone=slice(i*seconds*sr,(i+1)*seconds*sr)
        rows=[e for e in events if e['chapter']==c['name']]
        base, draw_track=chapter_plate(i,c,rows,mix[zone],sr,seconds)
        draw_track(cut[zone],c['color'],435)
        draw_track(mask[zone],'#efcf82',461)
        for n in range(seconds*FPS):
            t=i*seconds+n/FPS
            frame=base.copy(); d=ImageDraw.Draw(frame)
            x=100+round(812*n/(FPS*seconds))
            d.line((x,215,x,379),fill=PAPER,width=1)
            d.polygon([(x-4,212),(x+4,212),(x,218)],fill=PAPER)
            d.line((x,422,x,474),fill=PAPER,width=1)
            active=next((e for e in rows if int(e['first'])<=round(t*sr)<int(e['stop'])),None)
            info=f"CUT {active['id']}  /  TARGET ABSENT" if active else "TARGET SCORE"
            text(d,(48,505),info,'small',c['color'])
            text(d,(912,501),f'{t:05.2f} s','number',PAPER,'ra')
            if i==1 and n==40:
                frame.save(poster)
            proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError('FFmpeg movie encoder failed')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'release')
    parser.add_argument('--poster',type=Path,default=ROOT/'evidence'/'plate.png')
    ns=parser.parse_args(); build(ns.out,ns.poster)
