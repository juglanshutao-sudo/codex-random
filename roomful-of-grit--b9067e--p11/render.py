"""Rebuild the film, a frame, its contact print, or a physical grain audit."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from drawings import W,H,GROUPS,COUNTS,SCENES,RACK_TAG,mask
from sound import audio,write_wav

HERE=Path(__file__).resolve().parent
SCORE=json.loads((HERE/'score.json').read_text())
FPS=SCORE['fps']
FRAMES=FPS*SCORE['seconds']
TIMES=(4.55,6.55,8.45,10.05,12.05,14.10,17.05,18.9,20.7,22.12,23.23,28.8)
RIM=21000
TAG_IDS=slice(sum(COUNTS[:3]),sum(COUNTS[:4]))

def sample(weights,count,seed):
    rng=np.random.default_rng(seed)
    weights=np.asarray(weights,dtype=float)
    # Broad shapes take uneven handfuls, leaving bristle grooves and flaky deposits.
    fine=np.asarray(Image.fromarray(np.uint8(rng.uniform(0,255,(40,72)))).resize((W,H),Image.Resampling.BICUBIC))/255
    y_grid,x_grid=np.mgrid[:H,:W]
    channels=np.sin(.091*y_grid+.023*x_grid+.9*np.sin(.027*x_grid))
    weights=(weights*(.40+1.2*fine**2)*(.74+.26*channels**2)).ravel()
    cdf=np.cumsum(weights)
    # Stratify the density distribution: every mark receives its share of sand.
    u=(rng.random(count)+np.arange(count))*cdf[-1]/count
    offset=np.searchsorted(cdf,u,side='right')
    y,x=np.divmod(offset,W)
    points=np.column_stack((x,y))+rng.uniform(-.42,.42,(count,2))
    points+=rng.normal(0,.55,(count,2))
    return np.clip(points,(0,0),(W-1,H-1)).astype('f')

def assign(a,b):
    """Bijection within one authored material group by recursive spatial ranks."""
    dest=np.empty_like(a)
    def bisect(ia,ib,depth):
        if len(ia)<32:
            oa=np.lexsort((a[ia,1],a[ia,0]))
            ob=np.lexsort((b[ib,1],b[ib,0]))
            dest[ia[oa]]=b[ib[ob]]
            return
        axis=depth%2
        mid=len(ia)//2
        ia=ia[np.argpartition(a[ia,axis],mid)]
        ib=ib[np.argpartition(b[ib,axis],mid)]
        bisect(ia[:mid],ib[:mid],depth+1)
        bisect(ia[mid:],ib[mid:],depth+1)
    bisect(np.arange(len(a)),np.arange(len(b)),0)
    return dest

def smooth(v):
    v=np.clip(v,0,1)
    return v*v*(3-2*v)

class Film:
    def __init__(self,seed):
        self.seed=seed
        rng=np.random.default_rng(seed)
        self.poses={}
        last_masks={}
        for scene in SCENES:
            pose=[]
            for gi,(g,count) in enumerate(zip(GROUPS,COUNTS)):
                m=mask(scene,g)
                if g=='tag' and scene in RACK_TAG and 'offer' in self.poses:
                    delta=np.subtract(RACK_TAG[scene],RACK_TAG['offer']).astype('f')
                    pos=self.poses['offer'][TAG_IDS]+delta
                elif g in last_masks and np.array_equal(last_masks[g][0],m):
                    pos=last_masks[g][1]
                else:
                    target=sample(m,count,seed+100*(gi+1))
                    pos=assign(last_masks[g][1],target) if g in last_masks else target
                last_masks[g]=(m,pos)
                pose.append(pos)
            self.poses[scene]=np.vstack(pose)
        y,x=np.mgrid[:H,:W].astype('f')
        edge=np.minimum.reduce([x,W-1-x,y,H-1-y])
        border=np.exp(-edge/11)*(1+.75*np.sin(x*.042+y*.056)**2)
        self.rim=sample(border+.001,RIM,seed+777)
        self.width= .68+rng.random(sum(COUNTS)).astype('f')*.64
        self.brush_phase=rng.random(sum(COUNTS)).astype('f')
        self.mass=rng.uniform(.60,1.45,sum(COUNTS)+RIM).astype('f')
        # Fixed plate luminance. Only the light behind the sand changes at dawn.
        self.field=1.0-.28*((x-W*.47)/(W*.58))**2-.24*((y-H*.49)/(H*.67))**2
        self.field-=.15*np.exp(-edge/17)
        self.field+=rng.normal(0,.011,(H,W)).astype('f')
        self.window=np.exp(-((x-182)/155)**4-((y-178)/95)**2)
        self.horizon=np.exp(-((x-182)/121)**8-((y-184)/13)**2)
        self.glass=smooth((x-58)/5)*smooth((307-x)/5)*smooth((y-74)/5)*smooth((270-y)/6)
        self.xgrid,self.ygrid=x,y
        self.phase=[]
        for ges in SCORE['gestures']:
            a=self.poses[ges['from']]
            b=self.poses[ges['to']]
            follow=(a[:,0]/W if ges['stroke'] not in ('rake','withdraw') else 1-a[:,0]/W)
            if ges['stroke']=='scrape':
                follow=.6*a[:,1]/H+.4*follow
            self.phase.append(follow.astype('f'))
        self.rim_density=self.deposit(self.rim,self.mass[-RIM:])

    def coordinates(self,t):
        for i,g in enumerate(SCORE['gestures']):
            a=self.poses[g['from']]
            if t<g['start']:
                return a
            if t<=g['end']:
                b=self.poses[g['to']]
                u=(t-g['start'])/(g['end']-g['start'])
                q=np.clip((u-g['delay']*self.phase[i])/(1-g['delay']),0,1)
                q=smooth(q)
                if g['stroke']=='steps':
                    q=q-.048*np.sin(6*np.pi*q)
                curve=np.sin(np.pi*q)
                delta=b-a
                magnitude=np.minimum(1,np.linalg.norm(delta,axis=1)/28)
                shape=curve*magnitude
                xy=a+delta*q[:,None]
                if g['stroke']=='steps':
                    xy[:,1]-=np.abs(np.sin(q*3*np.pi))*4*magnitude
                else:
                    xy[:,1]+=g['bend']*shape*self.width
                    xy[:,0]+=shape*(np.sin(a[:,1]*.065+self.brush_phase*.6)*5)
                if g['from'] in RACK_TAG and g['to'] in RACK_TAG:
                    # The cord and stamped number travel as one already-formed object.
                    # Every grain in the fob experiences the same hand displacement.
                    progress=float(smooth(u))
                    lift=math.sin(math.pi*progress)*g['bend']
                    xy[TAG_IDS]=a[TAG_IDS]+delta[TAG_IDS]*progress
                    if np.any(delta[TAG_IDS]):
                        xy[TAG_IDS,1]+=lift
                return np.clip(xy,(0,0),(W-1,H-1)).astype('f')
        return self.poses[SCENES[-1]]

    @staticmethod
    def deposit(points,mass):
        x=np.clip(np.floor(points[:,0]+.5).astype('i'),0,W-1)
        y=np.clip(np.floor(points[:,1]+.5).astype('i'),0,H-1)
        return np.bincount(y*W+x,weights=mass,minlength=H*W).reshape(H,W).astype('f')

    def frame(self,n):
        t=n/FPS
        xy=self.coordinates(t)
        d=self.deposit(xy,self.mass[:-RIM])+self.rim_density
        # Neighbouring crystals cast a shared umbra; their individual cores remain.
        cloud=np.asarray(Image.fromarray(np.uint8(np.minimum(255,d*38))).filter(ImageFilter.GaussianBlur(1.12)),dtype='f')/38
        transmission=np.exp(-(.43*np.minimum(d,14)+1.02*cloud))
        morning=float(smooth((t-17.7)/11.5))
        light=self.field+.14*morning*self.window+.15*morning*self.horizon
        sunrise=float(smooth((t-23.1)/5.3))
        disc=(self.xgrid-154)**2+(self.ygrid-(203-31*sunrise))**2
        sun=smooth((17**2-disc)/70)*smooth((173-self.ygrid)/3)*sunrise*self.glass
        night=np.array([235,202,148],dtype='f')
        dawn=np.array([250,218,157],dtype='f')
        paper=night+(dawn-night)*morning
        pigment=np.array([34,24,27],dtype='f')
        rgb=pigment+(light[:,:,None]*paper-pigment)*transmission[:,:,None]
        # Slight amber along translucent edges, produced by local optical thickness.
        rgb[:,:,0]+=8*transmission*(1-transmission)
        morning_sky=morning*self.window*self.glass*transmission
        rgb[:,:,0]+=12*morning_sky
        rgb[:,:,1]-=12*morning_sky
        rgb[:,:,2]-=19*morning_sky
        rgb+=sun[:,:,None]*transmission[:,:,None]*np.array([20,42,85],dtype='f')
        return Image.fromarray(np.uint8(np.clip(rgb,0,255)))

def movie(film,path):
    with tempfile.TemporaryDirectory(dir=path.parent,prefix='.render-') as temp:
        tmp=Path(temp)
        wav=tmp/'foley.wav'
        write_wav(wav,audio(SCORE,film.seed+901))
        work=tmp/'picture.mp4'
        command=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
                 '-r',str(FPS),'-i','-','-i',str(wav),'-c:v','libx264','-threads','2','-preset','fast','-crf','19',
                 '-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart','-shortest',str(work)]
        with subprocess.Popen(command,stdin=subprocess.PIPE) as process:
            try:
                for n in range(FRAMES):
                    process.stdin.write(film.frame(n).tobytes())
            finally:
                process.stdin.close()
            if process.wait():
                raise RuntimeError('video encoder failed')
        os.replace(work,path)

def contact(video,path):
    indices=[round(t*FPS) for t in TIMES]
    expression='+'.join(f'eq(n\\,{i})' for i in indices)
    result=subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-i',str(video),'-vf',f'select={expression},scale=320:180',
                           '-fps_mode','passthrough','-f','rawvideo','-threads','1','-pix_fmt','rgb24','-'],capture_output=True,check=True)
    strip=np.frombuffer(result.stdout,np.uint8).reshape(-1,180,320,3)
    if len(strip)!=len(indices):
        raise ValueError('incomplete movie: expected 12 selected frames')
    sheet=Image.new('RGB',(996,834),'#241e1b')
    draw=ImageDraw.Draw(sheet)
    for i,(frame,idx) in enumerate(zip(strip,indices)):
        x=10+(i%3)*329
        y=10+(i//3)*205
        sheet.paste(Image.fromarray(frame),(x,y))
        draw.text((x,y+182),f'{idx//FPS:02d}s + {idx%FPS:02d}f',fill='#e8c994')
    sheet.save(path)

def audit(film):
    bounds=[]
    steps=[]
    counts=[]
    weights=[]
    prev=None
    for n in range(FRAMES):
        xy=film.coordinates(n/FPS)
        in_view=(xy[:,0]>=-.5)&(xy[:,0]<W-.5)&(xy[:,1]>=-.5)&(xy[:,1]<H-.5)
        counts.append(int(in_view.sum()+((film.rim[:,0]>=-.5)&(film.rim[:,0]<W-.5)&(film.rim[:,1]>=-.5)&(film.rim[:,1]<H-.5)).sum()))
        density=film.deposit(xy,film.mass[:-RIM])+film.rim_density
        bounds.append(int((density>.1).sum()))
        weights.append(float(density.sum(dtype='d')))
        if prev is not None:
            steps.append(float(np.linalg.norm(xy-prev,axis=1).max()))
        prev=xy
    transitions=[]
    for g in SCORE['gestures']:
        a,b=film.poses[g['from']],film.poses[g['to']]
        d=np.linalg.norm(b-a,axis=1)
        transitions.append({'from':g['from'],'to':g['to'],'moving_ids_over_2px':int((d>2).sum()),'seam_median_travel_px':round(float(np.median(d[:COUNTS[0]])),2),'witness_id':17991,'witness_from_xy':a[17991].round(2).tolist(),'witness_to_xy':b[17991].round(2).tolist()})
    return {'seed':film.seed,'frames':FRAMES,'id_domain':[0,sum(COUNTS)+RIM-1],'groups':dict(zip((*GROUPS,'rim'),(*COUNTS,RIM))),
            'projected_in_plate_min':min(counts),'projection_rule':'centres on edge pile into nearest rim pixel','occupied_pixels_min_max':[min(bounds),max(bounds)],
            'deposited_mass_min_max':[round(min(weights),3),round(max(weights),3)],'maximum_interframe_travel_px':round(max(steps),3),'transports':transitions,
            'rgb_sha256':{str(n):hashlib.sha256(film.frame(n).tobytes()).hexdigest() for n in [0,118,218,341,418,539]}}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    for cmd,default in [('movie','film/room-seven.mp4'),('frame','frame.png'),('audit','evidence/grains.json'),('sheet','film/contact.jpg')]:
        p=sub.add_parser(cmd)
        p.add_argument('--out',type=Path,default=Path(default))
        if cmd=='sheet':
            p.add_argument('--video',type=Path,default=Path('film/room-seven.mp4'))
        else:
            p.add_argument('--seed',type=int,default=SCORE['seed'])
        if cmd=='frame':
            p.add_argument('--number',required=True,type=int)
    a=parser.parse_args()
    if a.cmd!='sheet' and not 0<=a.seed<=2**32-1:
        parser.error('seed must be in 0..4294967295')
    if a.cmd=='frame' and not 0<=a.number<FRAMES:
        parser.error(f'frame number must be in 0..{FRAMES-1}')
    if a.cmd=='sheet' and not a.video.is_file():
        parser.error('video file does not exist')
    a.out.parent.mkdir(parents=True,exist_ok=True)
    try:
        if a.cmd=='sheet':
            contact(a.video,a.out)
        else:
            film=Film(a.seed)
            if a.cmd=='movie':
                movie(film,a.out)
            elif a.cmd=='frame':
                film.frame(a.number).save(a.out)
            else:
                a.out.write_text(json.dumps(audit(film),indent=2)+'\n')
    except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError) as e:
        parser.exit(1,f'render: {e}\n')
    print(a.out)
if __name__=='__main__':
    main()
