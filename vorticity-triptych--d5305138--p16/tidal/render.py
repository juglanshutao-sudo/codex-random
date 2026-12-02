"""Material mapping and direct-to-encoder film / edition print delivery."""
from __future__ import annotations
from functools import lru_cache
from pathlib import Path
import csv
import hashlib
import json
import shutil
import subprocess
import time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from .core import Fluid, Config
from .score import make_score, score_hash


@lru_cache(maxsize=24)
def font(size, serif=False):
    name = 'Noto Serif CJK SC' if serif else 'DejaVu Sans'
    if shutil.which('fc-match'):
        path=subprocess.check_output(['fc-match','-f','%{file}',name],text=True).strip()
        if path:
            return ImageFont.truetype(path,size)
    try:
        return ImageFont.truetype('DejaVuSans.ttf',size)
    except OSError:
        return ImageFont.load_default(size=size)


@lru_cache(maxsize=4)
def paper(height,width,seed):
    rng=np.random.default_rng(seed)
    grain=rng.normal(0,.0022,(height,width)).astype(np.float32)
    # A fixed surface, not time-varying noise or a substitute for flow detail.
    return grain


def plate(sim, size=(1920,1080), labels=False):
    a,b=sim.dye
    total=a+b
    gx,gy=np.gradient(total)
    grad=np.sqrt(gx*gx+gy*gy)
    edge=np.minimum(grad*2.6,.18)
    kind=sim.score['direction']
    if kind=='night':
        ca=np.array([.23,.69,.75],np.float32)
        cb=np.array([.94,.40,.17],np.float32)
        colour=np.array([.016,.024,.038],np.float32)+\
            (1-np.exp(-2*a[...,None]))*ca+(1-np.exp(-2*b[...,None]))*cb
        colour=np.minimum(colour,1)
    else:
        base=np.array([.955,.934,.883],np.float32)
        if kind=='curtain':
            absorb=total[...,None]*np.array([3.0,2.9,2.75],np.float32)
        elif kind=='reef':
            absorb=a[...,None]*np.array([.42,1.9,2.0],np.float32)+b[...,None]*np.array([2.9,1.3,.5],np.float32)
        else:
            absorb=a[...,None]*np.array([3.15,1.22,.83],np.float32)+b[...,None]*np.array([.38,1.26,3.0],np.float32)
        colour=base*np.exp(-absorb*.92)
        colour*=1-edge[...,None]
        # Small pigment-relief light, an artistic display transform only.
        colour*=np.clip(1+.12*gy-.09*gx,.92,1.08)[...,None]
        grain=paper(a.shape[0],a.shape[1],sim.score['material']['paper_seed'])
        colour+=grain[...,None]
        colour[~sim.dye_fluid]=base
    im=Image.fromarray(np.uint8(np.clip(colour,0,1)*255)).resize(size,Image.Resampling.LANCZOS)
    if labels:
        w,h=size
        overlay=Image.new('RGBA',size,(0,0,0,0))
        draw=ImageDraw.Draw(overlay)
        t=sim.frame/sim.cfg.fps
        chapter=min(2,int(t//24))
        ink=(40,55,55,175) if kind!='night' else (225,224,209,185)
        roman=('I','II','III')[chapter]
        english=sim.score['chapters'][chapter]['english']
        fs=max(11,round(w*.010))
        draw.text((int(w*.045),int(h*.945)),f'{roman}  /  {english}',font=font(fs),fill=ink)
        if t<5:
            alpha=int(210*min(1,t/.8,max(0,(5-t)/1.2)))
            draw.text((int(w*.045),int(h*.06)),'潮痕三联',font=font(round(w*.020),True),fill=(*ink[:3],alpha))
            draw.text((int(w*.046),int(h*.115)),'T I D E M A R K S',font=font(fs),fill=(*ink[:3],alpha))
        im=Image.alpha_composite(im.convert('RGBA'),overlay).convert('RGB')
    return im


def print_edition(sim, path, index):
    page=Image.new('RGB',(4200,2800),(246,243,233))
    page.paste(plate(sim,(3840,2160)),(180,175))
    draw=ImageDraw.Draw(page)
    roman=('I','II','III')[index]
    cn=sim.score['chapters'][index]['name']
    en=sim.score['chapters'][index]['english']
    draw.line((180,2430,4020,2430),fill=(183,182,167),width=2)
    draw.text((182,2480),f'{roman}   {cn}',font=font(66,True),fill=(34,52,52))
    draw.text((185,2590),f'TIDEMARKS   /   {en}',font=font(29),fill=(83,94,91))
    meta=f'{sim.frame/sim.cfg.fps:05.2f} s   /   SEED {sim.score["seed"]}   /   2026'
    box=draw.textbbox((0,0),meta,font=font(27))
    draw.text((4020-box[2],2600),meta,font=font(27),fill=(83,94,91))
    page.save(path,dpi=(300,300),optimize=True)


def contact_sheet(paths, output, title='潮痕三联  /  TIDEMARKS'):
    width,height=2220,1160
    page=Image.new('RGB',(width,height),(246,243,233))
    d=ImageDraw.Draw(page)
    d.text((48,32),title,font=font(36,True),fill=(35,52,52))
    d.text((50,92),'72 SECONDS  /  THREE CONTINUOUS MOVEMENTS  /  SILENT FILM',font=font(16),fill=(95,102,94))
    for row in range(3):
        y=150+row*328
        d.text((48,y+8),('I','II','III')[row],font=font(37,True),fill=(35,52,52))
        d.text((48,y+70),('分离','交换','余韵')[row],font=font(25,True),fill=(35,52,52))
        d.text((48,y+118),('00–24 s','24–48 s','48–72 s')[row],font=font(17),fill=(100,105,96))
        for col in range(4):
            item=paths[row*4+col]
            path,seconds=item['path'],item['seconds']
            im=Image.open(path).convert('RGB').resize((480,270),Image.Resampling.LANCZOS)
            x=190+col*498
            page.paste(im,(x,y))
            d.text((x,y+282),f'{seconds:05.2f} s',font=font(17),fill=(75,87,83))
    page.save(output,optimize=True)


def direction_studies(output):
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    items=[]
    names=[('seam','01  裂隙 / TIDAL SEAM'),('curtain','02  墨帘 / INK CURTAIN'),
           ('reef','03  围礁 / REEF ORBIT'),('night','04  夜航 / NIGHT CHANNELS')]
    for direction,name in names:
        start=time.monotonic()
        sim=Fluid(Config(nx=96,ny=54,dye_scale=2),make_score(direction=direction))
        for _ in range(38*24):
            sim.step()
        path=output/f'{direction}.png'
        plate(sim,(960,540)).save(path,optimize=True)
        items.append((path,name))
        print(f'direction {direction}: {time.monotonic()-start:.1f} s',flush=True)
    page=Image.new('RGB',(2050,1300),(246,243,233))
    d=ImageDraw.Draw(page)
    d.text((50,28),'FOUR FLOW COMPOSITIONS / 四种构图试验',font=font(31,True),fill=(34,50,50))
    for i,(path,name) in enumerate(items):
        x=50+(i%2)*1000; y=104+(i//2)*590
        page.paste(Image.open(path),(x,y))
        d.text((x,y+548),name,font=font(22,True),fill=(34,50,50))
    page.save(output/'four-directions.png',optimize=True)
    return output/'four-directions.png'


def render_film(recipe, output, config=None, size=(1920,1080), checkpoints=True):
    if not shutil.which('ffmpeg'):
        raise RuntimeError('FFmpeg is required for the film. Install it, or use the directions command for PNG studies.')
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    for name in ('frames','prints','checkpoints'):
        (output/name).mkdir(exist_ok=True)
    cfg=config or Config()
    sim=Fluid(cfg,recipe)
    total=recipe['duration']*cfg.fps
    movie=output/'tidemarks.mp4'
    w,h=size
    command=['ffmpeg','-hide_banner','-loglevel','warning','-y','-f','rawvideo','-pix_fmt','rgb24',
             '-s',f'{w}x{h}','-r',str(cfg.fps),'-i','-','-an','-c:v','libx264','-preset','medium',
             '-crf','18','-pix_fmt','yuv420p','-movflags','+faststart','-threads','2',str(movie)]
    log=open(output/'ffmpeg-render.log','w')
    process=subprocess.Popen(command,stdin=subprocess.PIPE,stderr=log)
    sample_seconds=[1,8,16,23,25,32,40,47,49,56,64,71]
    sample_frames={int(t*cfg.fps):t for t in sample_seconds}
    print_frames={int(t*cfg.fps):i for i,t in enumerate(recipe['print_seconds'])}
    snapshots=[]; peak_div=peak_speed=peak_flux=0.0
    start=time.monotonic(); rows=[]
    metrics_file=open(output/'simulation.csv','w',newline='')
    writer=None
    try:
        for _ in range(total):
            stats=sim.step()
            if writer is None:
                writer=csv.DictWriter(metrics_file,fieldnames=list(stats)); writer.writeheader()
            writer.writerow(stats)
            peak_div=max(peak_div,stats['divergence_after_linf'])
            peak_speed=max(peak_speed,stats['speed_max'])
            peak_flux=max(peak_flux,stats['closed_face_max'])
            process.stdin.write(plate(sim,size,labels=True).tobytes())
            if sim.frame in sample_frames:
                p=output/'frames'/f'f{sim.frame:04d}.jpg'
                plate(sim,(960,540),labels=False).save(p,quality=94,subsampling=0)
                snapshots.append({'path':str(p),'seconds':sample_frames[sim.frame]})
            if sim.frame in print_frames:
                idx=print_frames[sim.frame]
                print_edition(sim,output/'prints'/f'{idx+1:02d}-{recipe["chapters"][idx]["english"].lower()}.png',idx)
            if checkpoints and sim.frame in (576,1152,1728):
                sim.save(output/'checkpoints'/f'frame-{sim.frame:04d}.npz')
            if sim.frame % 144 == 0:
                print(f'{sim.frame}/{total} frames; {time.monotonic()-start:.1f}s wall; div={peak_div:.2g}',flush=True)
    finally:
        metrics_file.close()
        if process.stdin:
            process.stdin.close()
        process.wait(); log.close()
    if process.returncode:
        raise RuntimeError(f'FFmpeg exited {process.returncode}; see {output}/ffmpeg-render.log')
    contact_sheet(snapshots,output/'chapter-contact-sheet.png')
    report={'score_sha256':score_hash(recipe),'state_sha256':sim.state_hash(),'frames':total,
            'duration_seconds':total/cfg.fps,'fps':cfg.fps,'size':list(size),
            'flow_grid':[cfg.nx,cfg.ny],'dye_grid':[cfg.nx*cfg.dye_scale,cfg.ny*cfg.dye_scale],
            'wall_seconds':time.monotonic()-start,'peak_projected_divergence_linf':peak_div,
            'peak_speed':peak_speed,'peak_closed_face_flux':peak_flux,
            'final':sim.last_metrics,'ffmpeg_command':command,'silent':True}
    (output/'render-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    return report


def verify_media(output):
    output=Path(output)
    movie=output/'tidemarks.mp4'
    command=['ffprobe','-v','error','-count_frames','-show_format','-show_streams','-of','json',str(movie)]
    probe=json.loads(subprocess.check_output(command,text=True))
    decode=subprocess.run(['ffmpeg','-xerror','-v','error','-i',str(movie),'-f','null','-'],capture_output=True,text=True)
    images={}
    for p in sorted(output.glob('prints/*.png')):
        with Image.open(p) as im:
            im.verify()
        with Image.open(p) as im:
            images[p.name]={'size':list(im.size),'dpi':im.info.get('dpi')}
    result={'ffprobe':probe,'full_decode_returncode':decode.returncode,
            'full_decode_stderr':decode.stderr,'prints':images,
            'movie_bytes':movie.stat().st_size,
            'sha256':hashlib.file_digest(movie.open('rb'),'sha256').hexdigest()}
    streams=probe['streams']
    video=[s for s in streams if s['codec_type']=='video']
    assert len(video)==1 and not any(s['codec_type']=='audio' for s in streams)
    assert abs(float(probe['format']['duration'])-72)<.05
    assert video[0]['r_frame_rate']=='24/1'
    assert int(video[0]['nb_read_frames'])==1728
    assert decode.returncode==0 and not decode.stderr.strip()
    assert len(images)==3 and all(x['size']==[4200,2800] for x in images.values())
    (output/'media-verification.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
