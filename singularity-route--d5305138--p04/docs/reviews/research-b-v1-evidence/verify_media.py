import csv,json,subprocess
from pathlib import Path
from xml.etree import ElementTree as ET
p=Path('docs/reviews/research-b-v1-evidence');demo=p/'demo'
r=subprocess.run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(demo/'replay.mp4')],capture_output=True,text=True,check=True);(p/'regenerated-video-metadata.json').write_text(r.stdout);meta=json.loads(r.stdout);stream=meta['streams'][0];assert stream['nb_frames']=='80' and stream['duration']=='2.000000' and stream['avg_frame_rate']=='40/1'
sums=[]
for tag,path in [('original',Path('evidence/demo/replay.mp4')),('regenerated',demo/'replay.mp4')]:
 r=subprocess.run(['ffmpeg','-v','error','-i',str(path),'-f','framemd5','-'],capture_output=True,text=True,check=True);(p/(tag+'-video.framemd5.txt')).write_text(r.stdout);data=[s.strip().split(',')[-1].strip() for s in r.stdout.splitlines() if s and not s.startswith('#')];assert len(data)==80;sums.append(data)
assert sums[0]==sums[1] and len(set(sums[1]))==80
root=ET.parse(demo/'replay.svg').getroot();animations=[n for n in root.iter() if n.tag.endswith('animate')];assert len(animations)==1;anim=animations[0];assert len(anim.attrib['values'].split(';'))==81 and anim.attrib['dur']=='2s'
subprocess.run(['ffmpeg','-v','error','-i',str(demo/'replay.mp4'),'-vf','select=eq(n\\,79)','-frames:v','1',str(p/'regenerated-final.png')],capture_output=True,text=True,check=True)
raw=list(csv.DictReader((p/'stuck-output/trace.csv').open()));assert len(raw)==20 and all(all(float(row[f'q{k}'])==0 for k in (1,2,3)) for row in raw)
print(json.dumps({'video_frames':80,'distinct_decoded_frames':80,'duration_seconds':2,'fps':40,'all_decoded_frames_equal_committed_video':True,'svg_pose_count':81,'svg_duration':'2s','stuck_trace_rows':len(raw),'stuck_final_endpoint':[raw[-1]['x'],raw[-1]['y']]}))
