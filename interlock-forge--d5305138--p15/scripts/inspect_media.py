"""Decode real MP4 keyframes and create review contact sheets."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from interlock_forge.model import write_json
from interlock_forge.render import CREAM,INK,font

def main():
    reports=[]
    for slug in ('paired-slide','changed-key'):
        out=ROOT/'media'/slug;movie=out/'assembly.mp4';timeline=json.loads((out/'timeline.json').read_text());probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(movie)],text=True));streams=probe['streams'];video=next(s for s in streams if s['codec_type']=='video');frames=int(video['nb_frames'])
        if frames!=timeline['frames'] or video['width']!=1100 or video['height']!=760 or video['codec_name']!='h264' or any(s['codec_type']=='audio' for s in streams):raise ValueError(slug+' video metadata mismatch')
        forward=[s for s in timeline['timeline'] if s['phase']=='disassembly'];first_extract=next(i for i,s in enumerate(forward) if s['move']['kind']=='remove');indices=[0,forward[first_extract]['start_frame']-1,forward[first_extract]['end_frame_exclusive']-1,forward[-2]['end_frame_exclusive']-1,round(frames*.7),frames-1]
        sheet=Image.new('RGB',(1920,1044),CREAM);draw=ImageDraw.Draw(sheet);draw.text((24,22),slug.upper()+' / DECODED FILM FRAMES',font=font(28,True),fill=INK);cells=[]
        with tempfile.TemporaryDirectory(prefix='decode-',dir=out) as tmp:
            expr='+'.join('eq(n\\,'+str(i)+')' for i in indices);run=subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-i',str(movie),'-vf','select='+expr,'-fps_mode','passthrough',str(Path(tmp)/'%02d.png')],capture_output=True,text=True)
            if run.returncode:raise ValueError(run.stderr)
            paths=sorted(Path(tmp).glob('*.png'))
            if len(paths)!=len(indices):raise ValueError('not all requested movie frames decoded')
            for i,(path,frame) in enumerate(zip(paths,indices)):
                im=Image.open(path).convert('RGB');raw_hash=hashlib.sha256(im.tobytes()).hexdigest();im=im.resize((640,442),Image.Resampling.LANCZOS);x=(i%3)*640;y=80+(i//3)*482;sheet.paste(im,(x,y));draw.text((x+24,y+446),f'FRAME {frame:03d} / {frame/timeline["fps"]:.2f} s',font=font(19,True),fill=INK);cells.append({'frame':frame,'seconds':frame/timeline['fps'],'decoded_rgb_sha256':raw_hash})
        sheet.save(out/'film-contact.png');reports.append({'study':slug,'mp4_sha256':hashlib.sha256(movie.read_bytes()).hexdigest(),'codec':video['codec_name'],'size':[video['width'],video['height']],'pixel_format':video['pix_fmt'],'fps':video['r_frame_rate'],'frames':frames,'duration_seconds':float(video['duration']),'audio_streams':0,'contact_sheet':str((out/'film-contact.png').relative_to(ROOT)),'decoded_frames':cells});print(slug,frames,'frames',video['duration'],'seconds')
    write_json(ROOT/'evidence/video-inspection.json',reports)

if __name__=='__main__':main()
