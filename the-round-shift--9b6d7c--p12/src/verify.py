"""Decode the delivered movie, measure colored ink contours, and publish raw observations."""
import csv, json, math, subprocess, sys
from itertools import groupby
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from motion import CUTS,FPS,W,H,ROOT,SCORE

OUT=ROOT/'evidence/v2'
MOVIE=ROOT/'output/the-round-shift-v2.mp4'
# Coarse search windows are storyboard regions, not synthetic geometry samples.
REGIONS=[(492,268,96,150),(388,235,85,138),(568,261,106,169)]
STILLS=[0,84,176,286,288,410,597,600,750,909,912,1037,1152,1218,1272,1343]
def command(*args):
    return subprocess.check_output(list(map(str,args)))

def sample(movie,indices):
    # Compress contiguous numbers to avoid FFmpeg's expression-depth limit.
    groups=groupby(enumerate(indices),lambda item:item[1]-item[0])
    runs=[[frame for _,frame in group] for _,group in groups]
    cond='+'.join(f'between(n,{run[0]},{run[-1]})' for run in runs)
    raw=command('ffmpeg','-v','error','-threads','2','-i',movie,'-an','-filter_threads','1',
                '-vf',f"select='{cond}'",'-fps_mode','vfr','-f','rawvideo','-threads','1','-pix_fmt','rgb24','-')
    assert len(raw)==len(indices)*W*H*3,'selected-frame count mismatch'
    return dict(zip(indices,np.frombuffer(raw,np.uint8).reshape(-1,H,W,3)))

def measure(im,zone):
    sx,sy,lo,hi=zone
    y,x=np.mgrid[0:H,0:W]
    d=np.hypot(x-sx,y-sy)
    broad=(d>lo)&(d<hi)
    # Restrict by nominal ink hue plus codec tolerance. Radius is a fit, never supplied.
    rgb=im.astype(float)
    ring=(np.linalg.norm(rgb-[112,216,184],axis=2)<48)&broad
    yy,xx=np.nonzero(ring)
    assert len(xx)>450, 'ring pigment missing'
    for _ in range(2):
        mat=np.column_stack((xx,yy,np.ones(len(xx))))
        a,b,c=np.linalg.lstsq(mat,xx*xx+yy*yy,rcond=None)[0]
        cx,cy=a/2,b/2
        rad=math.sqrt(c+cx*cx+cy*cy)
        keep=np.abs(np.hypot(xx-cx,yy-cy)-rad)<2.3
        xx,yy=xx[keep],yy[keep]
    # Marker occupies a thinner inner belt, so signs and skin elsewhere are excluded.
    r=np.hypot(x-cx,y-cy)
    mark=(np.linalg.norm(rgb-[255,116,70],axis=2)<52)&(r>rad*.80)&(r<rad*.99)
    yy,xx=np.nonzero(mark)
    assert len(xx)>36,'asymmetric paint mark missing'
    angle=math.degrees(math.atan2(yy.mean()-cy,xx.mean()-cx))
    return np.array([cx,cy,rad,angle]),int(ring.sum()),len(xx)

def sheet(images,columns,width=272):
    height=width*9//16
    out=Image.new('RGB',(width*columns,(height+28)*math.ceil(len(images)/columns)),'#152333')
    draw=ImageDraw.Draw(out)
    for j,(pic,caption) in enumerate(images):
        x=(j%columns)*width;y=(j//columns)*(height+28)
        out.paste(Image.fromarray(pic).resize((width,height),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+9,y+height+7),caption,fill='#e4cfaa')
    return out

def main(movie=MOVIE):
    OUT.mkdir(parents=True,exist_ok=True)
    probe=json.loads(command('ffprobe','-v','error','-count_frames','-show_entries',
                 'stream=codec_name,codec_type,width,height,avg_frame_rate,nb_read_frames,duration,sample_rate',
                 '-of','json',movie))
    v,a=probe['streams']
    assert v['nb_read_frames']==str(FPS*SCORE['duration']) and v['avg_frame_rate']==f'{FPS}/1'
    assert (v['width'],v['height'],v['codec_name'])==(W,H,'h264')
    assert a['codec_type']=='audio' and float(a['duration'])==SCORE['duration']
    command('ffmpeg','-v','error','-xerror','-threads','2','-i',movie,'-map','0:v','-map','0:a','-f','null','-')
    (OUT/'decoded-streams.json').write_text(json.dumps(probe,indent=2)+'\n')
    indices=sorted(set(STILLS+[n for cut in CUTS for n in range(cut-4,cut+4)]))
    frames=sample(movie,indices)
    records=[]; stats=[]
    for i,(cut,zone) in enumerate(zip(CUTS,REGIONS)):
        measured=[]; pigments=[]
        for f in range(cut-4,cut+4):
            point,ring_count,marker_count=measure(frames[f],zone)
            measured.append(point);pigments.append((ring_count,marker_count))
        vals=np.stack(measured)
        vals[:,3]=np.degrees(np.unwrap(np.radians(vals[:,3])))
        for f,point,counts in zip(range(cut-4,cut+4),vals,pigments):
            records.append([i+1,f,round(f/FPS,6),*(round(z,4) for z in point),*counts])
        dif=np.diff(vals,axis=0)
        bridge=dif[3]
        adjacent=(dif[:3].mean(axis=0)+dif[4:].mean(axis=0))/2
        residual=np.abs(bridge-adjacent)
        side_medians=np.stack((np.median(dif[:3],axis=0),np.median(dif[4:],axis=0)))
        assert np.max(np.abs(side_medians[:,3]-bridge[3]))<1.0, f'cut {cut}: angular step differs on one side'
        sx,sy,_,hi=zone
        yy,xx=np.mgrid[0:H,0:W]
        exterior=np.hypot(xx-sx,yy-sy)>hi+10
        jump=np.abs(frames[cut].astype(float)-frames[cut-1].astype(float))[exterior].mean()
        stats.append(dict(cut=cut,bridge_step=bridge.tolist(),adjacent_mean_step=adjacent.tolist(),
                          before_median_step=side_medians[0].tolist(),after_median_step=side_medians[1].tolist(),
                          absolute_residual=residual.tolist(),exterior_rgb_mean_absolute_difference=float(jump)))
        assert max(residual[:3])<.8 and residual[3]<1.0, f'cut {cut}: motion discontinuity {residual}'
        assert jump>12,f'cut {cut}: background jump too small'
        imgs=[(frames[f],f'F{f:04}  |  {f/FPS:.3f}s') for f in range(cut-2,cut+2)]
        sheet(imgs,2,420).save(OUT/f'cut-{i+1}.jpg',quality=92)
    with (OUT/'cut-pixels.csv').open('w') as fh:
        writer=csv.writer(fh);writer.writerow(['cut','frame_zero_based','seconds','cx_px','cy_px','ring_radius_px','mark_degrees_cw','ring_pixels','mark_pixels'])
        writer.writerows(records)
    (OUT/'transitions.json').write_text(json.dumps(stats,indent=2)+'\n')
    sheet([(frames[f],f'{f/FPS:05.2f}s  |  F{f:04}') for f in STILLS],4,288).save(OUT/'storyboard.jpg',quality=92)
    Image.fromarray(frames[1343]).save(OUT/'last-frame.png')
    print('Decoded',v['nb_read_frames'],'frames plus AAC;',len(records),'original pixel measurements.')
    for s in stats:print('F',s['cut'],'residual',np.round(s['absolute_residual'],3),'background MAE',round(s['exterior_rgb_mean_absolute_difference'],2))

if __name__=='__main__':main(Path(sys.argv[1]) if len(sys.argv)>1 else MOVIE)
