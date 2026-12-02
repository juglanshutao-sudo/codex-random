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


def render_film(recipe, output, config=None, size=(1920,1080), checkpoints=True,
                segment_budget=None, recovery_checkpoint=None):
    """Encode durable 12-second segments; a lost execution cannot destroy completed work.

    A segment report is written last, after encoder success and an atomic state save.
    Re-running the same command resumes only verified, matching segments. The public
    deliverable is always the complete 72-second movie; budgeted calls report pending.
    """
    if not shutil.which('ffmpeg'):
        raise RuntimeError('FFmpeg with libx264 is required for film rendering.')
    if segment_budget is not None and segment_budget < 1:
        raise ValueError('segment_budget must be a positive integer.')
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    for name in ('frames','prints','checkpoints','segments'):
        (output/name).mkdir(exist_ok=True)
    cfg=config or Config()
    total=recipe['duration']*cfg.fps
    batch_frames=12*cfg.fps
    w,h=size
    from dataclasses import asdict
    from .core import NUMERICAL_VERSION
    signature={'score_sha256':score_hash(recipe),'config':asdict(cfg),'size':list(size),
               'numerical_version':NUMERICAL_VERSION,'material_version':'mineral-plate-1',
               'encoding':'libx264-medium-crf18-yuv420p-24fps'}
    fingerprint=hashlib.sha256(json.dumps(signature,sort_keys=True).encode()).hexdigest()
    existing_report=output/'render-report.json'
    if existing_report.exists():
        report=json.loads(existing_report.read_text())
        if report.get('render_fingerprint')!=fingerprint:
            raise ValueError('Output contains a different completed render. Select a new output directory.')
        final_movie=output/'tidemarks.mp4'
        if final_movie.exists() and report.get('movie_sha256')==hashlib.file_digest(final_movie.open('rb'),'sha256').hexdigest():
            return report
    recovered=None
    if recovery_checkpoint is not None:
        recovered=Fluid.load(recovery_checkpoint)
        if recovered.cfg!=cfg or score_hash(recovered.score)!=score_hash(recipe):
            raise ValueError('Recovery checkpoint must match the exact score and numerical config.')
        if recovered.frame % batch_frames:
            raise ValueError('Recovery checkpoint must lie on a 12-second segment boundary.')
    sample_seconds=[1,8,16,23,25,32,40,47,49,56,64,71]
    sample_frames={int(t*cfg.fps):t for t in sample_seconds}
    print_frames={int(t*cfg.fps):i for i,t in enumerate(recipe['print_seconds'])}
    completed=[];new_segments=0
    for start_frame in range(0,total,batch_frames):
        end_frame=min(start_frame+batch_frames,total)
        stem=f'segment-{start_frame:04d}-{end_frame:04d}'
        movie=output/'segments'/f'{stem}.mp4'
        part_report=output/'segments'/f'{stem}.json'
        part_csv=output/'segments'/f'{stem}.csv'
        checkpoint=output/'checkpoints'/f'frame-{end_frame:04d}.npz'
        if part_report.exists():
            record=json.loads(part_report.read_text())
            if record.get('render_fingerprint')!=fingerprint:
                raise ValueError('An existing segment belongs to a different score/render. Select a new output directory.')
            if movie.exists() and part_csv.exists() and checkpoint.exists() and record.get('movie_sha256')==hashlib.file_digest(movie.open('rb'),'sha256').hexdigest():
                verified=Fluid.load(checkpoint)
                if verified.state_hash()!=record['final_state_sha256']:
                    raise ValueError('Segment checkpoint hash mismatch.')
                if recovered is not None and recovered.frame==end_frame and verified.state_hash()!=recovered.state_hash():
                    raise ValueError('Cached prefix does not match the supplied recovery state.')
                if completed and record['initial_state_sha256']!=completed[-1]['final_state_sha256']:
                    raise ValueError('Cached segments do not form a continuous state chain.')
                completed.append(record)
                print(f'REUSED {stem}: {record["frames"]} closed frames',flush=True)
                continue
        if segment_budget is not None and new_segments>=segment_budget:
            return {'status':'render_pending','completed_frames':start_frame,'target_frames':total,
                    'complete_segments':len(completed),'render_fingerprint':fingerprint,
                    'next_command':'Repeat the same render command to continue; no film-length change.'}
        if recovered is not None and recovered.frame==start_frame:
            sim=Fluid.load(recovery_checkpoint)
            state_origin=str(recovery_checkpoint)
        elif start_frame:
            path=output/'checkpoints'/f'frame-{start_frame:04d}.npz'
            sim=Fluid.load(path)
            state_origin=str(path)
        else:
            sim=Fluid(cfg,recipe)
            state_origin='zero state from the frozen recipe'
        initial_hash=sim.state_hash()
        command=['ffmpeg','-hide_banner','-loglevel','warning','-y','-f','rawvideo','-pix_fmt','rgb24',
                 '-s',f'{w}x{h}','-r',str(cfg.fps),'-i','-','-an','-c:v','libx264','-preset','medium',
                 '-crf','18','-pix_fmt','yuv420p','-movflags','+faststart','-threads','2',str(movie)]
        log=open(output/'segments'/f'{stem}.log','w')
        process=subprocess.Popen(command,stdin=subprocess.PIPE,stderr=log)
        timer=time.monotonic();peak_div=peak_speed=peak_flux=0.0
        metrics_file=open(part_csv,'w',newline='');writer=None
        print(f'BEGIN {stem} from {state_origin}',flush=True)
        try:
            for _ in range(start_frame,end_frame):
                stats=sim.step()
                if writer is None:
                    writer=csv.DictWriter(metrics_file,fieldnames=list(stats));writer.writeheader()
                writer.writerow(stats)
                peak_div=max(peak_div,stats['divergence_after_linf'])
                peak_speed=max(peak_speed,stats['speed_max'])
                peak_flux=max(peak_flux,stats['closed_face_max'])
                process.stdin.write(plate(sim,size,labels=True).tobytes())
                if sim.frame in sample_frames:
                    plate(sim,(960,540)).save(output/'frames'/f'f{sim.frame:04d}.jpg',quality=94,subsampling=0)
                if sim.frame in print_frames:
                    idx=print_frames[sim.frame]
                    print_edition(sim,output/'prints'/f'{idx+1:02d}-{recipe["chapters"][idx]["english"].lower()}.png',idx)
                if sim.frame%72==0:
                    metrics_file.flush()
                    print(f'{sim.frame}/{total} frames; segment {time.monotonic()-timer:.1f}s; div={peak_div:.2g}',flush=True)
        finally:
            metrics_file.close()
            if process.stdin:process.stdin.close()
            process.wait();log.close()
        if process.returncode:
            raise RuntimeError(f'FFmpeg segment failed with {process.returncode}; see {stem}.log')
        if recovered is not None and recovered.frame==end_frame and sim.state_hash()!=recovered.state_hash():
            raise RuntimeError('Regenerated prefix does not match the original recovery checkpoint.')
        sim.save(checkpoint)
        encoded=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0',
                      '-show_entries','stream=nb_read_frames,r_frame_rate,width,height','-of','json',str(movie)],text=True))
        stream=encoded['streams'][0]
        if int(stream['nb_read_frames'])!=end_frame-start_frame:
            raise RuntimeError('Closed segment frame count differs from the simulated interval.')
        record={'render_fingerprint':fingerprint,'start_frame':start_frame,'end_frame':end_frame,
                'frames':end_frame-start_frame,'state_origin':state_origin,'initial_state_sha256':initial_hash,
                'final_state_sha256':sim.state_hash(),'peak_projected_divergence_linf':peak_div,
                'peak_speed':peak_speed,'peak_closed_face_flux':peak_flux,'final':sim.last_metrics,
                'wall_seconds':time.monotonic()-timer,'movie_bytes':movie.stat().st_size,
                'movie_sha256':hashlib.file_digest(movie.open('rb'),'sha256').hexdigest(),
                'ffprobe':encoded,'ffmpeg_command':command}
        temporary=part_report.with_suffix('.pending.json')
        temporary.write_text(json.dumps(record,indent=2)+'\n');temporary.replace(part_report)
        completed.append(record);new_segments+=1
        print(f'CLOSED {stem}: {record["frames"]} decoded frames; state {sim.state_hash()}',flush=True)
    # Join complete independent H.264 segments without re-encoding or timeline gaps.
    concat=output/'segments'/'concat.txt'
    concat.write_text(''.join(f"file 'segment-{r['start_frame']:04d}-{r['end_frame']:04d}.mp4'\n" for r in completed))
    movie=output/'tidemarks.mp4'
    join=['ffmpeg','-xerror','-v','error','-y','-f','concat','-safe','1','-i',str(concat),
          '-c','copy','-movflags','+faststart',str(movie)]
    result=subprocess.run(join,capture_output=True,text=True)
    (output/'ffmpeg-render.log').write_text(result.stderr)
    if result.returncode or result.stderr.strip():
        raise RuntimeError('Final concatenation failed; inspect ffmpeg-render.log.')
    with (output/'simulation.csv').open('w',newline='') as target:
        writer=None
        for record in completed:
            stem=f'segment-{record["start_frame"]:04d}-{record["end_frame"]:04d}'
            with (output/'segments'/f'{stem}.csv').open() as source:
                reader=csv.DictReader(source)
                if writer is None:
                    writer=csv.DictWriter(target,fieldnames=reader.fieldnames);writer.writeheader()
                writer.writerows(reader)
    snapshots=[{'path':str(output/'frames'/f'f{int(t*cfg.fps):04d}.jpg'),'seconds':t} for t in sample_seconds]
    contact_sheet(snapshots,output/'chapter-contact-sheet.png')
    report={**signature,'render_fingerprint':fingerprint,'state_sha256':completed[-1]['final_state_sha256'],
            'frames':total,'duration_seconds':total/cfg.fps,'fps':cfg.fps,'size':list(size),
            'flow_grid':[cfg.nx,cfg.ny],'dye_grid':[cfg.nx*cfg.dye_scale,cfg.ny*cfg.dye_scale],
            'wall_seconds':sum(r['wall_seconds'] for r in completed),
            'peak_projected_divergence_linf':max(r['peak_projected_divergence_linf'] for r in completed),
            'peak_speed':max(r['peak_speed'] for r in completed),
            'peak_closed_face_flux':max(r['peak_closed_face_flux'] for r in completed),
            'final':completed[-1]['final'],'silent':True,'concat_command':join,
            'movie_bytes':movie.stat().st_size,'movie_sha256':hashlib.file_digest(movie.open('rb'),'sha256').hexdigest(),
            'segments':completed,'recovery_checkpoint':str(recovery_checkpoint) if recovered is not None else None,
            'regenerated_prefix_matches_recovery':True if recovered is not None else None}
    temporary=existing_report.with_suffix('.pending.json')
    temporary.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');temporary.replace(existing_report)
    return report


def verify_media(output):
    output=Path(output)
    movie=output/'tidemarks.mp4'
    command=['ffprobe','-v','error','-count_frames','-show_format','-show_streams','-of','json',str(movie)]
    probe=json.loads(subprocess.check_output(command,text=True))
    decode=subprocess.run(['ffmpeg','-xerror','-v','error','-i',str(movie),'-f','null','-'],capture_output=True,text=True)
    # Rebuild the delivery contact sheet from actual encoded frames, not only the pre-encode arrays.
    seconds=[1,8,16,23,25,32,40,47,49,56,64,71]
    frames_dir=output/'frames'
    frames_dir.mkdir(exist_ok=True)
    selected='+'.join(f'eq(n\\,{int(t*24)-1})' for t in seconds)
    extraction=['ffmpeg','-xerror','-v','error','-y','-i',str(movie),
                '-vf',f'select={selected},scale=960:540','-fps_mode','vfr','-q:v','2',
                str(frames_dir/'decoded-%02d.jpg')]
    extracted=subprocess.run(extraction,capture_output=True,text=True)
    if extracted.returncode or extracted.stderr.strip():
        raise RuntimeError(f'Encoded-frame extraction failed: {extracted.stderr}')
    observations=[]
    for i,t in enumerate(seconds,1):
        source=frames_dir/f'decoded-{i:02d}.jpg'
        destination=frames_dir/f'f{int(t*24):04d}.jpg'
        source.replace(destination)
        observations.append({'path':str(destination),'seconds':t})
    contact_sheet(observations,output/'chapter-contact-sheet.png')
    boundaries=['ffmpeg','-xerror','-v','error','-y','-i',str(movie),
                '-vf','select=eq(n\\,0)+eq(n\\,1727)','-fps_mode','vfr',
                str(frames_dir/'boundary-%02d.png')]
    boundary_result=subprocess.run(boundaries,capture_output=True,text=True)
    if boundary_result.returncode or boundary_result.stderr.strip():
        raise RuntimeError(f'First/last frame extraction failed: {boundary_result.stderr}')
    images={}
    for p in sorted(output.glob('prints/*.png')):
        with Image.open(p) as im:
            im.verify()
        with Image.open(p) as im:
            images[p.name]={'size':list(im.size),'dpi':im.info.get('dpi')}
    with (output/'simulation.csv').open() as trace_file:
        trace=list(csv.DictReader(trace_file))
    assert [int(row['frame']) for row in trace]==list(range(1,1729)), 'Simulation trace must contain each frame exactly once.'
    assert all(float(row['closed_face_max'])==0 for row in trace)
    assert all(0<=float(row['dye_min'])<=float(row['dye_max'])<=4 for row in trace)
    report=json.loads((output/'render-report.json').read_text())
    segments=report.get('segments',[])
    assert len(segments)==6 and sum(part['frames'] for part in segments)==1728
    assert all(a['final_state_sha256']==b['initial_state_sha256'] for a,b in zip(segments,segments[1:]))
    trace_summary={'rows':len(trace),'contiguous_frames':True,'continuous_state_chain':True,
                   'peak_projected_divergence_linf':max(float(row['divergence_after_linf']) for row in trace),
                   'closed_face_max':0.0,'dye_bounds':[min(float(row['dye_min']) for row in trace),max(float(row['dye_max']) for row in trace)],
                   'chapter_end_states':[trace[n-1] for n in (576,1152,1728)]}
    assert trace_summary['peak_projected_divergence_linf']<1e-8, 'Master pressure projection exceeded the frozen tolerance.'
    result={'ffprobe':probe,'full_decode_returncode':decode.returncode,'numerical_trace':trace_summary,
            'full_decode_stderr':decode.stderr,'prints':images,
            'observed_frames_origin':'Extracted from the encoded MP4, after complete decoding.',
            'frame_extraction_command':extraction,'sample_seconds':seconds,
            'boundary_frame_extraction_command':boundaries,'boundary_frame_numbers':[0,1727],
            'movie_bytes':movie.stat().st_size,
            'sha256':hashlib.file_digest(movie.open('rb'),'sha256').hexdigest()}
    print_preview=Image.new('RGB',(2600,680),(246,243,233))
    preview_draw=ImageDraw.Draw(print_preview)
    preview_draw.text((40,24),'潮痕三联 / THE PRINT EDITION',font=font(28,True),fill=(35,52,52))
    for i,path in enumerate(sorted(output.glob('prints/*.png'))):
        with Image.open(path) as source:
            print_preview.paste(source.convert('RGB').resize((840,560),Image.Resampling.LANCZOS),(40+840*i,88))
    print_preview.save(output/'print-triptych-preview.png',optimize=True)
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
