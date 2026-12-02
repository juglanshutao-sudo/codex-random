"""Offline exact-mesh publication, orthographic z-buffer and certified motion film."""
import copy
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from .model import validate_recipe,write_json
from .mesh import piece_mesh
from .validator import validate_trace

CREAM=(242,237,223);INK=(36,45,43);MUTED=(107,115,107);RULE=(207,203,188)

def font(size,bold=False):
    candidates=[f'/usr/share/fonts/truetype/dejavu/DejaVuSans{"-Bold" if bold else ""}.ttf',f'/usr/share/fonts/truetype/liberation2/LiberationSans-{"Bold" if bold else "Regular"}.ttf']
    for path in candidates:
        if Path(path).exists():return ImageFont.truetype(path,size)
    try:return ImageFont.load_default(size=size)
    except TypeError:return ImageFont.load_default()

def _text(draw,xy,text,size=22,fill=INK,bold=False,max_width=None):
    f=font(size,bold)
    if max_width:
        while f.getlength(text)>max_width and size>12:size-=1;f=font(size,bold)
    draw.text(xy,text,font=f,fill=fill)

def _rgb(value):return tuple(int(value[i:i+2],16) for i in (1,3,5))

class Renderer:
    """Rasterize the actual eroded manufacturing triangles, with depth occlusion."""
    def __init__(self,recipe):
        self.r=validate_recipe(recipe);pitch=self.r['manufacturing']['pitch_mm'];inset=self.r['manufacturing']['inset_mm'];self.parts={}
        self.eye=np.array([7.,-9.,7.]);self.eye/=np.linalg.norm(self.eye);self.right=np.cross([0.,0.,1.],self.eye);self.right/=np.linalg.norm(self.right);self.up=np.cross(self.eye,self.right)
        light=np.array([-3.,-5.,9.]);light/=np.linalg.norm(light)
        for p in self.r['pieces']:
            vs,fs=piece_mesh(p['cells'],pitch,inset);vs=np.array(vs,dtype=float)/pitch;visible=[]
            for face in fs:
                a,b,c=vs[list(face)];normal=np.cross(b-a,c-a);normal/=np.linalg.norm(normal)
                if normal@self.eye<=1e-10:continue
                shade=.67+.31*max(float(normal@light),0.);colour=np.clip(np.array(_rgb(p['colour']))*shade+20,0,255).astype(np.uint8);visible.append((face,colour))
            self.parts[p['id']]={'vertices':vs,'faces':fs,'visible':visible,'colour':_rgb(p['colour'])}
        outline=np.array(self.r['outline']);self.center=(outline.min(axis=0)+outline.max(axis=0)+1)/2;self.extent=float((outline.max(axis=0)-outline.min(axis=0)+1).max())

    def project(self,points,w,h,span):
        q=np.asarray(points)-self.center;scale=min(w,h)/span
        return np.stack((q@self.right*scale+w/2,-q@self.up*scale+h/2,q@self.eye),axis=-1)

    def draw(self,w=600,h=500,offsets=None,active=None,span=None,arrows=None):
        offsets=offsets or {};active=set(self.parts) if active is None else set(active);span=span or self.extent*1.72
        canvas=np.empty((h,w,3),dtype=np.uint8);canvas[:]=CREAM;depth=np.full((h,w),-np.inf)
        for pid,part in self.parts.items():
            if pid not in active:continue
            projected=self.project(part['vertices']+np.array(offsets.get(pid,(0,0,0))),w,h,span)
            for face,colour in part['visible']:
                tri=projected[list(face)];x0=max(0,int(math.floor(tri[:,0].min())));x1=min(w-1,int(math.ceil(tri[:,0].max())));y0=max(0,int(math.floor(tri[:,1].min())));y1=min(h-1,int(math.ceil(tri[:,1].max())))
                if x1<x0 or y1<y0:continue
                a,b,c=tri;den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
                if abs(den)<1e-12:continue
                yy,xx=np.mgrid[y0:y1+1,x0:x1+1];xx=xx+.5;yy=yy+.5
                u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den;v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den;z=u*a[2]+v*b[2]+(1-u-v)*c[2]
                target=depth[y0:y1+1,x0:x1+1];mask=(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(z>target);target[mask]=z[mask];canvas[y0:y1+1,x0:x1+1][mask]=colour
        im=Image.fromarray(canvas)
        if arrows:
            d=ImageDraw.Draw(im)
            for start,end,label in arrows:
                pts=self.project([start,end],w,h,span)[:,:2];p,q=pts;vec=q-p;norm=np.linalg.norm(vec)
                if norm<1:continue
                uv=vec/norm;perp=np.array([-uv[1],uv[0]]);d.line([tuple(p),tuple(q)],fill=INK,width=3);d.polygon([tuple(q),tuple(q-uv*13+perp*6),tuple(q-uv*13-perp*6)],fill=INK)
                tx=int(q[0]+9);ty=int(q[1]-8);box=d.textbbox((tx,ty),label,font=font(17,True));d.rectangle((box[0]-4,box[1]-2,box[2]+4,box[3]+2),fill=CREAM);d.text((tx,ty),label,font=font(17,True),fill=INK)
        return im

def states_for(recipe,solution):
    offsets={p['id']:[0.,0.,0.] for p in recipe['pieces']};active=set(offsets);states=[(copy.deepcopy(offsets),set(active))]
    for m in solution['moves']:
        axis='xyz'.index(m['axis'])
        for pid in m['pieces']:offsets[pid][axis]+=m['distance']
        if m['kind']=='remove':active.remove(m['pieces'][0])
        states.append((copy.deepcopy(offsets),set(active)))
    return states

def _move_label(move,reverse=False):
    verb=('Insert' if reverse else 'Extract') if move['kind']=='remove' else 'Slide'
    distance=-move['distance'] if reverse else move['distance']
    return f"{verb} {' + '.join(move['pieces'])}   {distance:+d} {move['axis'].upper()}"

def _legend(draw,recipe,x,y,spacing=150):
    for i,p in enumerate(recipe['pieces']):
        px=x+i*spacing;draw.rectangle((px,y+4,px+17,y+21),fill=_rgb(p['colour']));_text(draw,(px+28,y),f"{p['id']}  {len(p['cells'])} v",19,bold=True)

def atlas(renderer,solution,path):
    r=renderer.r;states=states_for(r,solution);moves=solution['moves'];columns=3;panel_w=510;panel_h=425;top=180;rows=math.ceil((len(moves)+1)/columns);im=Image.new('RGB',(1560,top+rows*panel_h+100),CREAM);draw=ImageDraw.Draw(im)
    _text(draw,(35,30),'INTERLOCK / ASSEMBLY ATLAS',20,bold=True);_text(draw,(35,66),r['title'],38,bold=True,max_width=1480);_text(draw,(35,123),'Read forward to disassemble. Reverse the numbered moves to assemble.',21,fill=MUTED);draw.line((35,162,1525,162),fill=RULE,width=2)
    # One fixed camera fit spans every active state, so a lowered group never falls outside its panel.
    clouds=[part['vertices']+np.array(offsets[pid]) for offsets,active in states for pid,part in renderer.parts.items() if pid in active];cloud=np.concatenate(clouds);pr=cloud@renderer.right;pu=cloud@renderer.up
    oldcenter=renderer.center.copy();renderer.center=oldcenter+renderer.right*((pr.min()+pr.max())/2-oldcenter@renderer.right)+renderer.up*((pu.min()+pu.max())/2-oldcenter@renderer.up)
    span=1.14*max((pr.max()-pr.min())*320/490,pu.max()-pu.min())
    for index in range(len(moves)+1):
        col=index%columns;row=index//columns;x=25+col*panel_w;y=top+row*panel_h
        if index<len(moves):
            m=moves[index];offsets,active=states[index];pid=m['pieces'][0];start=renderer.parts[pid]['vertices'].mean(axis=0)+np.array(offsets[pid]);axis='xyz'.index(m['axis']);end=start.copy();end[axis]+=1.4*(1 if m['distance']>0 else -1)
            picture=renderer.draw(490,320,offsets,active,span,[(start,end,'+'.join(m['pieces']))]);label=f'{index+1:02d}  {_move_label(m)}';caption='Move the named pieces together.' if m['kind']=='prepare' else 'Set the separated piece aside.'
        else:
            picture=renderer.draw(490,320,span=span);label='RETURN / exact assembly';caption='The reverse certificate restores every offset.'
        im.paste(picture,(x,y));_text(draw,(x+10,y+330),label,22,bold=True,max_width=480);_text(draw,(x+10,y+367),caption,18,fill=MUTED,max_width=480)
    renderer.center=oldcenter;foot=top+rows*panel_h;_legend(draw,r,40,foot+5);m=r['manufacturing'];_text(draw,(40,foot+47),f"{m['pitch_mm']:g} mm pitch / {2*m['inset_mm']:g} mm nominal mating gap / digitally verified",18,fill=MUTED);im.save(path)

def parts_and_exploded(renderer,out):
    r=renderer.r;pieces=r['pieces'];rows=math.ceil(len(pieces)/2);im=Image.new('RGB',(1200,170+rows*440+70),CREAM);draw=ImageDraw.Draw(im)
    _text(draw,(40,30),'INTERLOCK / PIECE CATALOG',20,bold=True);_text(draw,(40,75),r['title'],34,bold=True,max_width=1120);_text(draw,(40,125),'Connected manufacturing solids / assembly coordinates retained in STL',19,fill=MUTED);old=renderer.center.copy();m=r['manufacturing']
    for i,p in enumerate(pieces):
        x=20+(i%2)*590;y=170+(i//2)*440;vs=renderer.parts[p['id']]['vertices'];renderer.center=(vs.min(axis=0)+vs.max(axis=0))/2;picture=renderer.draw(570,335,active={p['id']},span=renderer.extent*1.85);im.paste(picture,(x,y));bounds=(vs.max(axis=0)-vs.min(axis=0))*m['pitch_mm'];_text(draw,(x+20,y+338),f"{p['id']} / {len(p['cells'])} voxels",25,bold=True);_text(draw,(x+20,y+378),' x '.join(f'{n:.2f}' for n in bounds)+' mm',19,fill=MUTED)
    renderer.center=old;_text(draw,(40,im.height-48),'Each piece is one closed manifold. Physical print and fit testing remain open.',18,fill=MUTED);im.save(out/'piece-catalog.png')
    im=Image.new('RGB',(1200,1050),CREAM);draw=ImageDraw.Draw(im);_text(draw,(40,32),'INTERLOCK / SEPARATED OVERVIEW',20,bold=True);_text(draw,(40,77),r['title'],34,bold=True,max_width=1120)
    placements=((3,0,1.3),(-1.5,-5.5,0),(0,0,-3),(-3,1.5,.3),(3,2.5,2.5),(-3,-2.5,-2.5),(0,4,0),(4,0,-3));offsets={p['id']:placements[i] for i,p in enumerate(pieces)}
    picture=renderer.draw(1120,790,offsets=offsets,span=renderer.extent*3.15);im.paste(picture,(40,150));_legend(draw,r,40,955);_text(draw,(40,1000),'This is a spatial overview. The numbered atlas supplies the certified motion.',18,fill=MUTED);im.save(out/'exploded.png')

def poster(renderer,solution,path,hero=None):
    r=renderer.r;im=Image.new('RGB',(1600,1050),CREAM);draw=ImageDraw.Draw(im);_text(draw,(65,38),'INTERLOCK FORGE',22,bold=True);_text(draw,(1045,42),'THE JOINERY STUDIES',18,fill=MUTED,bold=True);draw.line((65,100,1535,100),fill=RULE,width=2)
    if hero:
        picture=Image.open(hero).convert('RGB');picture.thumbnail((930,770));im.paste(picture,(55+(930-picture.width)//2,170+(770-picture.height)//2))
    else:im.paste(renderer.draw(930,770,span=renderer.extent*1.82),(55,170))
    title=r['title'].split(' / ',1);serial=title[0] if len(title)==2 else 'STUDY';name=title[-1];_text(draw,(1020,155),serial,94,bold=True,max_width=515);_text(draw,(1020,285),name,40,bold=True,max_width=515);_text(draw,(1020,350),'A verified route through the solid.',22,fill=MUTED,max_width=515)
    metrics=solution['metrics'];fr=solution['first_release'];m=r['manufacturing'];entries=[('FIRST KEY',metrics['removal_order'][0]),('FIRST RELEASE',f"level {fr['minimum_level']}"),('PATH LEVELS',' . '.join(map(str,metrics['level_profile']))),('CONNECTED PARTS',str(len(r['pieces']))),('NOMINAL CUBE',f"{renderer.extent*m['pitch_mm']:g} mm")]
    for i,(label,value) in enumerate(entries):
        y=421+i*62;_text(draw,(1020,y),label,15,fill=MUTED,bold=True);_text(draw,(1275,y-5),value,27,bold=True,max_width=250)
    draw.line((1020,760,1530,760),fill=RULE,width=2);_text(draw,(1020,792),'CONNECTED SOLIDS',17,bold=True);_text(draw,(1020,832),'Whole-piece inset, connected bridges.',20,fill=MUTED);_text(draw,(1020,865),'Swept path + exact reverse assembly.',20,fill=MUTED);_legend(draw,r,65,973);_text(draw,(1020,976),f"{m['pitch_mm']:g} mm pitch / {2*m['inset_mm']:g} mm gap",18,fill=MUTED);im.save(path)

def blender_hero(renderer,out):
    binary=shutil.which('blender')
    if not binary:raise ValueError('Blender is required for --blender, but no executable was found')
    pitch=renderer.r['manufacturing']['pitch_mm'];payload={'title':renderer.r['title'],'parts':[{'id':pid,'vertices':(part['vertices']*pitch).tolist(),'faces':part['faces'],'colour':[x/255 for x in part['colour']]} for pid,part in renderer.parts.items()]}
    inp=out/'blender-scene.json';write_json(inp,payload);target=out/'blender-hero.png';run=subprocess.run([binary,'--background','--threads','4','--python',str(Path(__file__).with_name('blender_scene.py')),'--',str(inp.resolve()),str(target.resolve())],text=True,capture_output=True,timeout=180)
    (out/'blender.log').write_text(run.stdout+run.stderr)
    if run.returncode or not target.exists():raise ValueError('Blender render failed; inspect '+str(out/'blender.log'))
    return target

def film(renderer,solution,out,fps):
    if type(fps) is not int or not 4<=fps<=30:raise ValueError('video fps must be an integer in 4..30')
    ffmpeg=shutil.which('ffmpeg');ffprobe=shutil.which('ffprobe')
    if not ffmpeg or not ffprobe:raise ValueError('FFmpeg and ffprobe are required for --video')
    states=states_for(renderer.r,solution);moves=solution['moves'];timeline=[];count=0;width=1100;height=760
    # Precompute exact frame count to keep the progress bar tied to real footage.
    total=2*fps+2*sum(round((1.3 if m['kind']=='prepare' else 1.5)*fps) for m in moves)
    with tempfile.TemporaryDirectory(prefix='frames-',dir=out) as temp:
        frames=Path(temp)
        def frame(offsets,active,caption,phase):
            nonlocal count
            im=Image.new('RGB',(width,height),CREAM);d=ImageDraw.Draw(im);_text(d,(42,27),'INTERLOCK FORGE / MOTION STUDY',18,bold=True);_text(d,(42,66),renderer.r['title'],31,bold=True,max_width=1010);im.paste(renderer.draw(1020,510,offsets,active,renderer.extent*2.7),(40,122));_text(d,(42,650),caption,28,bold=True,max_width=1010);_text(d,(42,693),phase+' / axis translations / removed parts set aside',17,fill=MUTED);d.line((42,735,1058,735),fill=RULE,width=4);d.line((42,735,42+1016*(count+1)/total,735),fill=INK,width=4);im.save(frames/f'{count:05d}.png');count+=1
        for _ in range(fps):frame(*states[0],'Assembled / ready to unlock','DISASSEMBLY')
        for reverse in (False,True):
            indices=reversed(range(len(moves))) if reverse else range(len(moves))
            for i in indices:
                m=moves[i];before,after=(states[i+1],states[i]) if reverse else (states[i],states[i+1]);n=round((1.3 if m['kind']=='prepare' else 1.5)*fps);start=count
                for j in range(n):
                    t=(j+1)/n;t=t*t*(3-2*t);offsets={pid:[before[0][pid][k]*(1-t)+after[0][pid][k]*t for k in range(3)] for pid in before[0]};active=before[1]|after[1] if j<n-1 else after[1]
                    frame(offsets,active,f'{i+1:02d} / '+_move_label(m,reverse),'ASSEMBLY' if reverse else 'DISASSEMBLY')
                timeline.append({'phase':'assembly' if reverse else 'disassembly','source_move':i+1,'move':m,'start_frame':start,'end_frame_exclusive':count})
        for _ in range(fps):frame(*states[0],'Reassembled / every offset restored','EXACT RETURN')
        target=out/'assembly.mp4';run=subprocess.run([ffmpeg,'-hide_banner','-y','-framerate',str(fps),'-i',str(frames/'%05d.png'),'-c:v','libx264','-pix_fmt','yuv420p','-crf','20','-movflags','+faststart',str(target)],text=True,capture_output=True,timeout=180);(out/'ffmpeg.log').write_text(run.stdout+run.stderr)
        if run.returncode:raise ValueError('FFmpeg encoding failed; see '+str(out/'ffmpeg.log'))
    probe=subprocess.run([ffprobe,'-v','error','-show_streams','-show_format','-of','json',str(target)],capture_output=True,text=True,check=True);metadata=json.loads(probe.stdout);write_json(out/'ffprobe.json',metadata)
    result={'schema':1,'recipe_hash':renderer.r['fingerprint'],'fps':fps,'frames':count,'duration_seconds':count/fps,'motion_interpolation':'smoothstep along independently verified straight axial segments','silent':True,'timeline':timeline};write_json(out/'timeline.json',result);return result

def render_publication(recipe,solution,out_dir,video=False,blender=False,fps=12):
    r=validate_recipe(recipe);v=validate_trace(r,solution)
    if not isinstance(solution,dict) or solution.get('status')!='solved' or not v['valid']:raise ValueError('render requires a complete independently valid solution')
    out=Path(out_dir)
    if (out/'render-manifest.json').exists() and json.loads((out/'render-manifest.json').read_text()).get('recipe_hash')!=r['fingerprint']:raise ValueError('render destination belongs to a different recipe revision; choose a new directory')
    out.mkdir(parents=True,exist_ok=True);renderer=Renderer(r);hero=blender_hero(renderer,out) if blender else None
    atlas(renderer,solution,out/'assembly-atlas.png');parts_and_exploded(renderer,out);poster(renderer,solution,out/'poster.png',hero)
    movie=film(renderer,solution,out,fps) if video else None
    if movie is None and (out/'timeline.json').exists() and (out/'assembly.mp4').exists():
        prior=json.loads((out/'timeline.json').read_text())
        if prior.get('recipe_hash')==r['fingerprint']:movie=prior
    assets=['poster.png','assembly-atlas.png','piece-catalog.png','exploded.png']
    if hero:assets.append(hero.name)
    if movie:assets.append('assembly.mp4')
    manifest={'schema':1,'recipe_hash':r['fingerprint'],'renderer':'exact manufacturing triangles; CPU orthographic z-buffer; optional Blender Cycles CPU','blender_generated_this_run':bool(hero),'video_generated_this_run':video,'assets':assets,'validation':v,'video':movie};write_json(out/'render-manifest.json',manifest);return manifest
