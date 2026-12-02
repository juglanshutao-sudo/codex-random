"""Real CLI composition workflow; new outputs only, original V1 artifacts immutable."""
from pathlib import Path
import copy,hashlib,json,subprocess,sys
from PIL import Image,ImageSequence
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from pinjoint import __version__
from pinjoint.score import load,save
from pinjoint.composition import read_data,write_data


def main():
    evidence=ROOT/'evidence/v3';evidence.mkdir(parents=True,exist_ok=True)
    examples=ROOT/'examples/v3';examples.mkdir(parents=True,exist_ok=True)
    log=[]
    def call(label,*argv,expected=0):
        r=subprocess.run([sys.executable,'-m','pinjoint',*map(str,argv)],cwd=ROOT,capture_output=True,text=True)
        log.append({'label':label,'argv':['python3','-m','pinjoint',*map(str,argv)],'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
        (evidence/'workflow-commands.json').write_text(json.dumps(log,indent=2)+'\n')
        if r.returncode!=expected:raise RuntimeError(f'{label}: {r.returncode}\n{r.stderr}\n{r.stdout}')
        print(label,r.returncode,flush=True)
    # A compatible rig with visibly different arm lengths and shoulder placement.
    rig=load(ROOT/'examples/wave.json');rig['rig']['name']='The Long-sleeved Visitor'
    for name in ('left_arm','right_arm'):
        rig['rig']['chains'][name]['lengths']=[.64,.56]
        rig['rig']['chains'][name]['anchor'][0]*=1.08
    rig['stage'].update(bounds=[-2.,-.45,3.8,3.7],subtitle='Walk, wave, offer — a performance assembled from gestures',grain=.18)
    save(rig,examples/'visitor-rig.json',overwrite=True)
    specs=[('walk','step',['root','rotation','left_leg','right_leg'],6),('wave','wave',['left_arm','right_arm'],5),
           ('offering','bow',['left_arm','right_arm','rotation'],5),('lowering','bow',['root'],5)]
    for name,source,tracks,end in specs:
        call('extract-'+name,'clip',ROOT/'examples'/f'{source}.json','--end',end,'--tracks',*tracks,'--out',examples/f'{name}.clip.json','--force')
    # A reusable clip edit: alter a selected interior local key, then blend its influence.
    clip=read_data(examples/'wave.clip.json');key=next(k for k in clip['channels']['targets']['right_arm'] if abs(k['time']-2.5)<1e-9)
    edited=[key['value'][0]-.015,key['value'][1]+.015]
    call('edit-clip','clip-key',examples/'wave.clip.json','--track','right_arm','--time',2.5,'--value',*edited,'--curve','smoother','--out',examples/'wave-edited.clip.json','--force')
    plan=examples/'performance.plan.json'
    call('init-performance','compose-init',examples/'visitor-rig.json','--duration',9,'--title','A visitor at the paper bridge','--out',plan,'--force')
    call('layer-walk','layer',plan,'--name','Cross the bridge','--clip',examples/'walk.clip.json','--at',0,'--duration',4,'--contacts','import','--hold','--out',plan,'--force')
    call('layer-wave','layer',plan,'--name','A travelling greeting','--clip',examples/'wave-edited.clip.json','--at',.35,'--duration',3.5,'--weight',.85,'--fade-in',.3,'--fade-out',.45,'--out',plan,'--force')
    call('layer-offering','layer',plan,'--name','An offering','--clip',examples/'offering.clip.json','--at',4.4,'--duration',4.1,'--weight',1,'--fade-in',.3,'--fade-out',.6,'--out',plan,'--force')
    call('layer-lowering','layer',plan,'--name','A small bow','--clip',examples/'lowering.clip.json','--at',4.4,'--duration',4.1,'--mode','additive','--fade-in',.3,'--fade-out',.6,'--out',plan,'--force')
    score=examples/'performance.json'
    call('compile','compose',plan,'--out',score,'--report',evidence/'performance-report.json','--force')
    call('recover-plan','plan-reopen',score,'--out',examples/'reopened.plan.json','--force')
    call('recompile','compose',examples/'reopened.plan.json','--out',examples/'recompiled.json','--report',evidence/'recompiled-report.json','--force')
    exact_compile=score.read_bytes()==(examples/'recompiled.json').read_bytes()
    out=ROOT/'outputs/v3/performance'
    call('render-performance','render',score,'--out',out,*(['--force'] if out.exists() else []))
    part=ROOT/'outputs/v3/range'
    call('render-range','render',score,'--out',part,'--start',2.13,'--end',5.37,'--formats','svg,sheet',*(['--force'] if part.exists() else []))
    replay=ROOT/'outputs/v3/replayed-range'
    call('replay-range','replay',part,'--out',replay,*(['--force'] if replay.exists() else []))
    full=read_data(out/'poses.json');partial=read_data(part/'poses.json')
    exact_range=partial==[f for f in full if 2.13<=f['time']<5.37]
    exact_replay=(part/'poses.json').read_bytes()==(replay/'poses.json').read_bytes() and (part/'representative.svg').read_bytes()==(replay/'representative.svg').read_bytes()
    # Intentionally competing foot ownership; rejection then explicit later-owner selection.
    contact_clip=copy.deepcopy(read_data(examples/'walk.clip.json'))
    for c in contact_clip['contacts']:
        if c['chain']=='left_leg':c['anchor_normalized'][0]+=1.2
    write_data(contact_clip,examples/'conflicting-walk.clip.json',True)
    conflict=examples/'conflict.plan.json'
    call('create-conflict','layer',plan,'--name','Conflicting left foothold','--clip',examples/'conflicting-walk.clip.json','--at',0,'--duration',4,'--contacts','import','--hold','--weight',.6,'--out',conflict,'--force')
    call('reject-conflict','compose',conflict,'--out',examples/'rejected.json','--report',evidence/'rejected-report.json','--force',expected=2)
    rejection_wrote_nothing=not (examples/'rejected.json').exists() and not (evidence/'rejected-report.json').exists()
    assert rejection_wrote_nothing
    call('select-later-owner','compose',conflict,'--contact-policy','later','--out',examples/'conflict.json','--report',evidence/'conflict-report.json','--force')
    # An unreachable goal retained after composition: no silent projection to a safe target.
    over=read_data(examples/'wave.clip.json')
    for k in over['channels']['targets']['right_arm']:
        if 1.3<=k['time']<=3.8:k['value']=[2.0,.8]
    write_data(over,examples/'overreach.clip.json',True)
    overplan=examples/'overreach.plan.json'
    call('overreach-layer','layer',plan,'--name','An impossible invitation','--clip',examples/'overreach.clip.json','--at',.35,'--duration',3.5,'--weight',1,'--fade-in',.5,'--fade-out',.5,'--out',overplan,'--force')
    call('compile-overreach','compose',overplan,'--out',examples/'overreach.json','--report',evidence/'overreach-report.json','--force')
    badout=ROOT/'outputs/v3/overreach'
    call('render-overreach','render',examples/'overreach.json','--out',badout,'--start',1,'--end',3,'--formats','svg,mp4,sheet','--diagnostic',*(['--force'] if badout.exists() else []))
    # Decode actual delivered MP4 frames; expose exact probes and GIF timing.
    media={}
    for name,folder,stamp in [('performance',out,5.8),('overreach',badout,1)]:
        decode_command=['ffmpeg','-v','error','-i',str(folder/'animation.mp4'),'-f','null','-']
        r=subprocess.run(decode_command,capture_output=True,text=True)
        if r.returncode:raise RuntimeError(r.stderr)
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(stamp),'-i',str(folder/'animation.mp4'),'-frames:v','1',str(evidence/(name+'-decoded.png'))],check=True)
        media[name]={'full_decode_exit':r.returncode,'decode_command':decode_command,'decode_stderr':r.stderr,'probe':read_data(folder/'video-probe.json')}
    with Image.open(out/'animation.gif') as im:
        durations=[frame.info.get('duration',0) for frame in ImageSequence.Iterator(im)]
        media['performance']['gif']={'frames':len(durations),'duration_ms':sum(durations),'size':im.size}
        im.seek(len(durations)//2);im.convert('RGB').save(evidence/'performance-gif-decoded.png')
    before=read_data(ROOT/'evidence/v2/v1-artifacts-before.json')
    changed=[p for p,h in before.items() if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
    result={'tool_version':__version__,'rejected_conflict_wrote_nothing':rejection_wrote_nothing,'exact_compile_after_plan_reopen':exact_compile,'exact_range_vs_full':exact_range,'exact_range_pose_and_svg_replay':exact_replay,
            'original_v1_changed_files':changed,'performance_frames':len(full),'range_frames':len(partial),'media':media,
            'performance':read_data(evidence/'performance-report.json'),'conflict':read_data(evidence/'conflict-report.json'),
            'overreach':read_data(evidence/'overreach-report.json')}
    write_data(result,evidence/'results.json',True)
    assert exact_compile and exact_range and exact_replay and not changed
    print(json.dumps({k:v for k,v in result.items() if k not in ('performance','conflict','overreach','media')},indent=2))
if __name__=='__main__':main()
