"""Print source transport and decoded contrast; make a reading-size contact print."""
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from render import COUNTS,FPS,FRAMES,SCORE,W,H,Film
frames=[373,399,409,418,433,522]
expression='+'.join(f'eq(n\\,{i})' for i in frames)
raw=subprocess.check_output(['ffmpeg','-v','error','-i','film/room-seven.mp4','-vf',f'select={expression}',
                             '-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-threads','1','-'])
decoded=np.frombuffer(raw,np.uint8).reshape(len(frames),H,W,3)
sheet=Image.new('RGB',(768,780),'#241e1b')
draw=ImageDraw.Draw(sheet)
for i,(frame,number) in enumerate(zip(decoded,frames)):
    x,y=384*(i%2),260*(i//2)
    sheet.paste(Image.fromarray(frame).crop((318,58,696,292)),(x+3,y+3))
    draw.text((x+5,y+238),f'{number//FPS:02d}s + {number%FPS:02d}f',fill='#e8c994')
sheet.save('evidence/handoff.jpg',quality=92)
lum=decoded[-1]@np.array([.2126,.7152,.0722])
contrasts=[]
for x in (557,640):
    stem=float(np.median(lum[108:125,x-1:x+2]))
    glass=float(np.median(lum[108:125,x+9:x+17]))
    assert glass-stem>100
    contrasts.append({'hook_x':x,'median_stem_luma':round(stem,2),'median_clear_glass_luma':round(glass,2)})
film=Film(SCORE['seed'])
tag=slice(sum(COUNTS[:3]),sum(COUNTS[:4]))
arrivals={scene:np.median(film.poses[scene][tag],axis=0) for scene in ('offer','above','hung','open','leave','day')}
assert arrivals['above'][0]-arrivals['offer'][0]>100
assert arrivals['hung'][1]-arrivals['above'][1]>30
for scene in ('open','leave','day'):
    assert np.array_equal(film.poses['hung'][tag],film.poses[scene][tag])
rigid_error=0.
base=film.poses['offer'][tag]
for n in range(377,FRAMES):
    displacement=film.coordinates(n/FPS)[tag]-base
    rigid_error=max(rigid_error,float(np.ptp(displacement,axis=0).max()))
assert rigid_error<.001
report={'maximum_tag_shear_px_after_pickup':round(rigid_error,6),'decoded_mp4_frame_numbers':frames,'decoded_empty_hook_contrast':contrasts,
        'tag_group':{'identities':COUNTS[3],'centres_median':{key:[round(float(v),2) for v in point] for key,point in arrivals.items()},
                     'identical_from_seating_through_final_frame':True},
        'seam_witness_18308':{key:film.poses[key][18308].round(1).tolist() for key in ('bed','key','lower','day')}}
Path('evidence/handoff.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False))
