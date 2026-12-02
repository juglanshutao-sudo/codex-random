"""New dated derivations of lost B V1 PNGs; never claim old PNG byte identity."""
from pathlib import Path
import json,subprocess,hashlib,datetime,csv,shutil
from PIL import Image,ImageDraw
from singularity_route.control import Arm
from singularity_route.visual import replay
E=Path(__file__).parent;old=E.parent/'research-b-v1-evidence';stage=E/'v1-image-restoration';stage.mkdir(exist_ok=True)
stamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
manifest=json.loads((old/'source-manifest.json').read_text());current=json.loads((E/'source-manifest.json').read_text())
a={r['path']:r['sha256'] for r in manifest['files']};b={r['path']:r['sha256'] for r in current['files']}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source=Path('evidence/demo/replay.mp4'); assert sha(source)==a['evidence/demo/replay.mp4']
assert a['singularity_route/visual.py']==b['singularity_route/visual.py']
commands=[]
def run(args):
    result=subprocess.run(args,capture_output=True,text=True)
    label=f'command-{len(commands)+1:02d}'
    (stage/f'{label}.stdout.txt').write_text(result.stdout);(stage/f'{label}.stderr.txt').write_text(result.stderr)
    commands.append(dict(argv=args,returncode=result.returncode,stdout=str(stage/f'{label}.stdout.txt'),stderr=str(stage/f'{label}.stderr.txt')))
    result.check_returncode();return result.stdout

def hashes(text):return [s.strip().split(',')[-1].strip() for s in text.splitlines() if s and not s.startswith('#')]
for tag,path in [('original',source),('regenerated',old/'demo/replay.mp4')]:
    output=run(['ffmpeg','-v','error','-i',str(path),'-f','framemd5','-'])
    actual=hashes(output); historical=hashes((old/f'{tag}-video.framemd5.txt').read_text())
    assert actual==historical and len(actual)==80
ids=[0,20,40,60,79]
run(['ffmpeg','-v','error','-i',str(source),'-vf','select='+ '+'.join(f'eq(n\\,{i})' for i in ids),'-vsync','vfr',str(stage/'initial-frame-%02d.png')])
run(['ffmpeg','-v','error','-i',str(old/'demo/replay.mp4'),'-vf','select=eq(n\\,79)','-frames:v','1',str(stage/'regenerated-final.png')])
frames=[Image.open(stage/f'initial-frame-{j+1:02d}.png').convert('RGB') for j in range(5)]
w,h=frames[0].size;contact=Image.new('RGB',(5*w,h+30),'white');draw=ImageDraw.Draw(contact)
for j,(i,fr) in enumerate(zip(ids,frames)):
    contact.paste(fr,(j*w,30));draw.text((j*w+8,8),f'frame {i}, playback {i/40:.3f} s',fill='black')
contact.save(stage/'initial-video-contact.png')
records=[]
for name in [f'initial-frame-{j+1:02d}.png' for j in range(5)]+['initial-video-contact.png','regenerated-final.png']:
    destination=old/name;assert not destination.exists(),str(destination)
    shutil.copyfile(stage/name,destination)
    records.append(dict(destination=str(destination),source_video=str(old/'demo/replay.mp4') if name=='regenerated-final.png' else str(source),kind='new derived PNG from surviving video; original PNG bytes unavailable',sha256=sha(destination)))
# An additional missing old still was discovered during inventory. Re-render it
# from surviving V1 input/trajectory with the byte-identical V1 visual module.
arm=Arm(**json.loads((old/'stuck-arm.json').read_text()))
path=np_path=[[float(r['x']),float(r['y'])] for r in csv.DictReader((old/'stuck-path.csv').open())]
rows=[{k:float(v) for k,v in r.items()} for r in csv.DictReader((old/'stuck-output/trace.csv').open())]
recovered=stage/'stuck-render';recovered.mkdir(exist_ok=True);replay(arm,path,rows,recovered)
destination=old/'stuck-output/frame.png';assert not destination.exists();shutil.copyfile(recovered/'frame.png',destination)
records.append(dict(destination=str(destination),source='saved V1 stuck-arm.json/stuck-path.csv/stuck-output/trace.csv; visual.py hash identical to V1',kind='new rendering of missing additional still, not original PNG recovery',sha256=sha(destination)))
result=dict(reviewer='/root/research_b',restored_at_utc=stamp,original_review_commit=manifest['commit'],
            current_bound_commit=current['commit'],old_report_conclusions_unchanged=True,overwritten_existing_files=False,
            historical_video_frame_checksums_match=True,original_video_sha256=sha(source),
            old_renderer_source_sha256=a['singularity_route/visual.py'],requested_derived_pngs=7,additional_missing_still=1,
            records=records,commands=commands)
(E/'v1-image-restoration.json').write_text(json.dumps(result,indent=2)+'\n')
(E/'v1-image-restoration.md').write_text(f'''# Dated P04 B V1 image reconstruction\n\nActual reviewer /root/research_b performed these operations at {stamp}. The seven lost derived PNGs were newly decoded/contact-rendered from surviving video. All 80 decoded frame hashes for each source match the saved original V1 framemd5 logs, and the production video bytes match the old source manifest. The missing PNG file bytes were not available, so these are not claimed to be recovered original PNG files or to have been created at the old review time. The contact sheet is a newly generated equivalent layout.\n\nInventory also found the old stuck-output/frame.png missing. It was newly rendered from the surviving saved V1 input and trace using visual.py, whose hash is identical to its V1 manifest. Old data, logs and review conclusions were not overwritten. Full source hashes, paths, current operation logs and new file hashes are in v1-image-restoration.json. All restored images are inspected again during the V3 review.\n''')
print(json.dumps({k:v for k,v in result.items() if k not in ('commands','records')},indent=2));print('\n'.join(r['destination'] for r in records))
