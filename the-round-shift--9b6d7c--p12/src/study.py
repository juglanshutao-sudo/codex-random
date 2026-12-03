"""Build a portrait motion study directly from decoded V2 images, without repainting them."""
import csv, subprocess, tempfile
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
from motion import CUTS, FPS, ROOT
from verify import MOVIE, sample

WIDTH, HEIGHT=360,640
CHAPTER_FRAMES=6*FPS
END_FRAME=1332
OUT=ROOT/'output/motion-study.mp4'
EVIDENCE=ROOT/'evidence/v3'
CHAPTERS=(
    ('滚筒交给手电','洗衣房  /  夜岗','衣褶翻下去，反光瓣从同一处转出来。',(492,268,166)),
    ('手电交给锅盖','夜岗  /  早餐摊','顺着橙色漆痕，看锅盖上的月牙压纹。',(388,235,152)),
    ('锅盖交给车轮','早餐摊  /  首班车','金属盖换成橡胶胎，左下的漆痕继续前行。',(568,261,180)),
)
# All four windows crop one decoded final street frame, in master pixels.
PORTRAITS=(
    ('洗衣工',(74,289,143,365)),
    ('门卫',(322,295,380,358)),
    ('摊主',(531,282,591,347)),
    ('司机',(883,302,929,348)),
)
BG='#1f2934'; INK='#f3e2bb'; LIGHT='#b6c5b9'; ORANGE='#f19966'
@lru_cache
def font(size,serif=False):
    family='Noto Serif CJK SC' if serif else 'Noto Sans CJK SC'
    filename=subprocess.check_output(['fc-match','-f','%{file}',family],text=True)
    if not filename:raise RuntimeError('Install Noto CJK fonts.')
    return ImageFont.truetype(filename,size,index=2)

def label(draw,xy,text,size,fill=INK,serif=False):
    draw.text(xy,text,font=font(size,serif),fill=fill)

def study_source_frame(output_frame):
    chapter,local=divmod(output_frame,CHAPTER_FRAMES)
    if chapter==3:return END_FRAME
    # Forty-eight source frames played as 144 frames. Hard cut is on local frame 72.
    return CUTS[chapter]-24+local//3

def prepare():
    indices=sorted({study_source_frame(f) for f in range(4*CHAPTER_FRAMES)})
    frames={}
    for start in range(0,len(indices),24):
        for i,pix in sample(MOVIE,indices[start:start+24]).items():
            frames[i]=Image.fromarray(pix)
    with (ROOT/'evidence/v2/cut-pixels.csv').open() as stream:
        measurements={int(row['frame_zero_based']):row for row in csv.DictReader(stream)}
    return frames,measurements

def top(draw,chapter,title,subtitle):
    label(draw,(14,8),'夜班的圆  /  剪辑观察册',13,LIGHT)
    label(draw,(310,9),f'0{chapter+1} / 04',11,ORANGE)
    draw.line((14,36,346,36),fill='#596261')
    label(draw,(14,44),title,27,INK,True)
    label(draw,(15,91),subtitle,12,LIGHT)

def cut_page(f,src,measurement):
    chapter,local=divmod(f,CHAPTER_FRAMES)
    title,places,note,(cx,cy,r)=CHAPTERS[chapter]
    source=study_source_frame(f)
    canvas=Image.new('RGB',(WIDTH,HEIGHT),BG); d=ImageDraw.Draw(canvas)
    top(d,chapter,title,places)
    canvas.paste(src.resize((360,202),Image.Resampling.LANCZOS),(0,119))
    label(d,(14,326),'同一段画面的局部',13,LIGHT)
    # Same fixed region on both sides keeps the circle's screen-space travel visible.
    area=src.crop((cx-r,cy-r,cx+r,cy+r))
    canvas.paste(area.resize((212,212),Image.Resampling.LANCZOS),(15,354))
    d.line((241,354,241,566),fill='#53615e')
    label(d,(251,358),'源片帧',12,LIGHT);label(d,(250,377),f'{source:04d}',23)
    label(d,(251,429),'播放速度',12,LIGHT);label(d,(249,449),'1/3 ×',20)
    if measurement:
        label(d,(251,501),'漆痕方位',12,LIGHT)
        deg=float(measurement['mark_degrees_cw'])%360
        label(d,(250,521),f'{deg:.0f}°',20,ORANGE)
    else:
        label(d,(251,501),'切前' if source<CUTS[chapter] else '切后',13,ORANGE)
    d.line((14,580,346,580),fill='#596261')
    label(d,(14,589),note,14)
    label(d,(15,616),f'{source/FPS:06.3f} s   /   切点 {CUTS[chapter]/FPS:.3f} s',11,LIGHT)
    return canvas

def street_page(src):
    canvas=Image.new('RGB',(WIDTH,HEIGHT),BG);d=ImageDraw.Draw(canvas)
    top(d,3,'四个人在同一条街','首班车到站  /  55.500 秒')
    canvas.paste(src.resize((360,202),Image.Resampling.LANCZOS),(0,119))
    label(d,(14,325),'末镜的同一帧，分四处看',14,LIGHT)
    for i,(name,box) in enumerate(PORTRAITS):
        x=14+(i%2)*170;y=359+(i//2)*129
        crop=src.crop(box).resize((91,91),Image.Resampling.LANCZOS)
        canvas.paste(crop,(x,y))
        label(d,(x+97,y+33),name,17)
        d.line((x,y+104,x+154,y+104),fill='#596261')
    return canvas

def build():
    frames,measured=prepare()
    last=street_page(frames[END_FRAME])
    EVIDENCE.mkdir(exist_ok=True,parents=True)
    mapping=[]
    with tempfile.TemporaryDirectory(dir=OUT.parent) as tmp:
        dest=Path(tmp)/'study.mp4'
        args=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','360x640',
              '-r',str(FPS),'-i','-','-an','-c:v','libx264','-threads','2','-preset','fast',
              '-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
        with subprocess.Popen(args,stdin=subprocess.PIPE) as enc:
            for f in range(4*CHAPTER_FRAMES):
                s=study_source_frame(f)
                image=last if f>=3*CHAPTER_FRAMES else cut_page(f,frames[s],measured.get(s))
                enc.stdin.write(image.tobytes())
                mapping.append((f,s))
            enc.stdin.close()
            if enc.wait():raise RuntimeError('Portrait encoder failed.')
        dest.replace(OUT)
    with (EVIDENCE/'frame-map.csv').open('w') as stream:
        writer=csv.writer(stream);writer.writerow(['study_frame','feature_frame']);writer.writerows(mapping)
    print(f'Wrote {OUT.name}, {len(mapping)} portrait frames from {len(frames)} master samples.')

if __name__=='__main__':build()
