"""Fresh V3 evidence: graph oracle, real CLI recovery, manufacturing and media.

Nothing is read from a prior V3 result. The original three recipe geometries and
V1 certificates are fixed inputs; prior certificates are only comparison targets.
The destination must be new so a failed experiment cannot erase its predecessor.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from interlock_forge import __version__
from interlock_forge.model import load_recipe,make_recipe,write_json
from interlock_forge.search import SearchSession,canonical_json
from interlock_forge.validator import validate_trace
from interlock_forge.mesh import audit_mesh,read_stl
from tests.graph_oracle import enumerate_graph


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(canonical_json(value)).hexdigest()
def require(condition,message):
    if not condition:raise RuntimeError(message)


class Recorder:
    def __init__(self,out):self.out=out;self.commands=[]
    def run(self,name,args,code=0,timeout=120):
        start=time.monotonic();run=subprocess.run(list(map(str,args)),cwd=ROOT,capture_output=True,text=True,timeout=timeout)
        log=self.out/'logs'/(name+'.txt');log.parent.mkdir(parents=True,exist_ok=True)
        log.write_text('COMMAND: '+json.dumps(list(map(str,args)))+'\n'+run.stdout+run.stderr)
        self.commands.append({'name':name,'argv':list(map(str,args)),'exit_code':run.returncode,'expected_exit_code':code,'elapsed_seconds':time.monotonic()-start,'log':str(log.relative_to(self.out))})
        write_json(self.out/'commands.json',self.commands)
        require(run.returncode==code,name+' failed; see '+str(log));return run
    def cli(self,name,*args,code=0,timeout=120):return self.run(name,[sys.executable,'-m','interlock_forge',*args],code,timeout)


def graph_matrix(out):
    reports=[]
    for slug in ('apprentice','paired-slide','changed-key'):
        recipe=load_recipe(ROOT/'examples'/(slug+'.json'));work=out/'matrix'/slug;work.mkdir(parents=True)
        mono=SearchSession(recipe,max_seconds=120);continuous=mono.run();require(continuous['status']=='solved',slug+' continuous search failed')
        previous=json.loads((ROOT/'examples'/(slug+'.solution.json')).read_text())
        require(continuous['moves']==previous['moves'],slug+' V1 action sequence changed')
        write_json(work/'continuous.solution.json',continuous);mono_meta=mono.save(work/'continuous.checkpoint.gz')
        split=SearchSession(recipe,max_seconds=120);stages=[]
        for index,units in enumerate((0,1,2,17,997,5000,50000,200000)):
            result=split.run(pause_after=units);path=work/(f'stage-{index:02d}.checkpoint.gz');metadata=split.save(path)
            stages.append({'invocation_work_allowance':units,'reason':result['reason'],'phase':result['active_phase'],'actual_cumulative_work':split.work_units,'tasks':result['search_tasks'],'checkpoint':metadata})
            split=SearchSession.load(path,recipe)
            if result['finished']:break
        require(result['finished'] and split.logical_state()==mono.logical_state(),slug+' segmented graph differs')
        validation=validate_trace(recipe,result);require(validation['valid'],slug+' sweep/reverse validation failed')
        write_json(work/'segmented.solution.json',result);write_json(work/'validation.json',validation)
        first=enumerate_graph(recipe,first_only=True)
        require(first['moves']==continuous['first_release']['witness'],slug+' independent first-release path differs')
        oracle={'first_release_minimum':len(first['moves']),'first_states':len(first['states']),'first_work_units':first['work_units'],'first_discovery_sha256':digest(first['states'])}
        if slug!='changed-key':
            full=enumerate_graph(recipe);task=mono.tasks[0]
            observed=[(row[0],tuple(tuple(row[1][k:k+3]) for k in range(0,len(row[1]),3))) for row in task.nodes]
            require(full['states']==observed and full['moves']==continuous['moves'] and full['expanded_order']==task.expanded_ids and full['work_units']==task.work['units'],slug+' independent full graph differs')
            oracle.update(full_discovery_match=True,full_states=len(full['states']),full_work_units=full['work_units'])
        reports.append({'study':slug,'recipe_hash':recipe['fingerprint'],'same_v1_actions':True,'same_segmented_logical_state':True,'logical_state_sha256':digest(mono.logical_state()),'metrics':continuous['metrics'],'first_release':continuous['first_release'],'work_units':mono.work_units,'tasks':continuous['search_tasks'],'continuous_checkpoint':mono_meta,'segmented_runtime':split.runtime,'independent_cell_set_oracle':oracle,'stages':stages,'validation':validation})
        print(slug,'same graph/path/work;',mono.work_units,'atomic units;',mono_meta['bytes'],'gzip bytes',flush=True)
    small=[]
    for parts in ({'A':[(0,0,0)],'B':[(1,0,0)]},{'A':[(0,0,0),(0,1,0)],'B':[(1,0,0)],'C':[(1,1,0)]}):
        recipe=make_recipe(parts);oracle=enumerate_graph(recipe,radius=1,depth_limit=5);run=SearchSession(recipe,mode='full',radius=1,max_depth=5);result=run.run();rows=run.tasks[0].nodes
        states=[(row[0],tuple(tuple(row[1][k:k+3]) for k in range(0,len(row[1]),3))) for row in rows]
        require(states==oracle['states'] and result['moves']==oracle['moves'] and run.work_units==oracle['work_units'],'small independent graph mismatch')
        small.append({'piece_count':len(parts),'cells':parts,'discovered':len(states),'work_units':run.work_units,'discovery_sha256':digest(states),'moves':result['moves'],'independent_match':True})
    write_json(out/'search-matrix.json',{'version':__version__,'studies':reports,'small_graphs':small,'oracle_source':'tests/graph_oracle.py; only collections/itertools, no production imports','clock_scope':'graph work must match exactly; measured time and reconstruction overhead need not match'})
    boundaries=[];recipe=load_recipe(ROOT/'examples'/'paired-slide.json')
    for index,config in enumerate(({'max_work':0},{'max_nodes':0},{'max_states':1},{'max_seconds':1e-12},{'max_depth':1},{'radius':0},{'max_group':1})):
        run=SearchSession(recipe,**config);result=run.run();require(result['status']=='unknown','bounded failure mislabeled solved');path=out/'boundaries'/(str(index)+'.checkpoint.gz');run.save(path)
        restored=SearchSession.load(path,recipe);require(restored.logical_state()==run.logical_state(),'bounded checkpoint mismatch')
        boundaries.append({'limits':config,'reason':result['reason'],'finished':result['finished'],'resumable':result['resumable'],'work_units':run.work_units,'tasks':result['search_tasks'],'checkpoint':str(path.relative_to(out))})
    write_json(out/'budget-boundaries.json',boundaries)


def custom_cli(out,rec):
    work=out/'custom';work.mkdir();source=work/'source.json';recipe=work/'recipe.json';solution=work/'solution.json'
    rec.cli('01-init','init',source,'--preset','paired-slide','--title','Workshop restart / source')
    rec.cli('02-revise','revise',source,recipe,'--first-key','B','--min-level','3','--title','Workshop restart / 40 mm study','--note','V3 saved-search workshop branch')
    rec.cli('03-edit','edit',recipe,'--transfer','0,0,0','D','C','--pitch','10','--inset','.15','--colour','B','#126f73','--note','Transfer one voxel, choose 10 mm pitch and 0.30 mm nominal interface gap')
    rec.cli('04-inspect','inspect',recipe,'--slices')
    budget=work/'budget.checkpoint.gz';manual=work/'manual.checkpoint.gz';progress=work/'progress.checkpoint.gz';complete=work/'complete.checkpoint.gz'
    rec.cli('05-budget','solve',recipe,'-o',solution,'--states','1','--seconds','120','--checkpoint',budget)
    first=json.loads(solution.read_text());require(first['reason']=='state_budget' and first['pending_admission'],'missing state-budget pending admission');write_json(work/'budget.solution.json',first)
    rec.cli('06-one-unit','resume',recipe,budget,'-o',solution,'--checkpoint-out',manual,'--add-states','99999','--pause-after','1')
    second=json.loads(solution.read_text());require(second['session_work_units']==first['session_work_units']+1 and second['reason']=='manual_pause','pending admission re-queried');write_json(work/'manual.solution.json',second)
    rec.cli('07-pause','resume',recipe,manual,'-o',solution,'--checkpoint-out',progress,'--pause-after','5000')
    third=json.loads(solution.read_text());require(third['reason']=='manual_pause','expected mid-node pause');write_json(work/'progress.solution.json',third)
    rec.cli('08-finish','resume',recipe,progress,'-o',solution,'--checkpoint-out',complete)
    result=json.loads(solution.read_text());require(result['status']=='solved' and result['targets_met'],'custom recovery failed')
    rec.cli('09-validate','validate',recipe,solution,'-o',work/'validation.json')
    mono_path=work/'continuous.solution.json';rec.cli('10-continuous','solve',recipe,'-o',mono_path,'--seconds','120')
    mono=json.loads(mono_path.read_text());require(result['moves']==mono['moves'] and result['search_tasks']==mono['search_tasks'] and result['session_work_units']==mono['session_work_units'],'CLI split/continuous difference')
    before=sha(complete);info=rec.cli('11-info','checkpoint-info',complete);write_json(work/'checkpoint-info.json',json.loads(info.stdout));require(sha(complete)==before,'inspection changed snapshot')
    rec.cli('12-terminal-repeat','resume',recipe,complete,'--checkpoint-out',work/'terminal-repeat.checkpoint.gz','-o',work/'terminal-repeat.solution.json')
    repeated=json.loads((work/'terminal-repeat.solution.json').read_text());require(repeated['session_work_units']==result['session_work_units'] and repeated['search_tasks']==result['search_tasks'],'terminal resume did search work')
    rec.cli('13-reject-config','resume',recipe,complete,'--radius','7',code=2);require(sha(complete)==before,'rejected configuration changed snapshot')
    wrong=work/'changed-recipe.json';rec.cli('14-change-design','edit',recipe,'-o',wrong,'--inset','.18');rec.cli('15-reject-design','resume',wrong,complete,code=2);require(sha(complete)==before,'rejected recipe changed snapshot')
    rec.cli('16-reject-alias','resume',recipe,complete,'-o',complete,'--checkpoint-out',work/'rejected-alias.gz',code=2);require(sha(complete)==before and not (work/'rejected-alias.gz').exists(),'input alias was modified')
    rec.cli('17-export','export',recipe,'--solution',solution,'--out-dir',work/'parts')
    write_json(out/'custom-route.json',{'version':__version__,'recipe_hash':load_recipe(recipe)['fingerprint'],'processes':'Each recorded CLI command starts a new Python interpreter','state_budget_work':first['session_work_units'],'manual_work':second['session_work_units'],'progress_work':third['session_work_units'],'completed_work':result['session_work_units'],'same_continuous_discovery_parents_work':True,'terminal_repeat_work_unchanged':True,'read_only_info_unchanged':True,'mismatched_configuration_recipe_and_alias_rejected':True,'result':result})
    return recipe,solution,result


def signal_runs(out,rec,recipe,expected):
    require(os.name=='posix','POSIX signals required for this evidence route');reports=[]
    for number in (signal.SIGINT,signal.SIGTERM):
        name=number.name;path=out/'custom'/(name+'.checkpoint.gz');solution=out/'custom'/(name+'.solution.json');args=[sys.executable,'-m','interlock_forge','solve',str(recipe),'--seconds','120','--checkpoint',str(path),'-o',str(solution)]
        proc=subprocess.Popen(args,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE);started=time.monotonic()
        try:
            ready=proc.stdout.readline();require('Search ready' in ready,'signal handler not ready')
            time.sleep(.02);proc.send_signal(number);stdout,stderr=proc.communicate(timeout=30)
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()
        (out/'logs'/(name+'.txt')).write_text('COMMAND: '+json.dumps(args)+'\n'+ready+stdout+stderr)
        require(proc.returncode==0,'signal checkpoint failed');paused=json.loads(solution.read_text());require(paused['reason']=='interrupt_pause' and paused['pause_signal']==name and paused['session_work_units']>0,'not a real in-progress signal pause');write_json(out/'custom'/(name+'.paused.json'),paused)
        rec.cli('resume-'+name,'resume',recipe,path,'--checkpoint-out',out/'custom'/(name+'.completed.gz'),'-o',solution)
        final=json.loads(solution.read_text());require(final['search_tasks']==expected['search_tasks'] and final['moves']==expected['moves'],'signal recovery changed graph')
        reports.append({'signal':name,'argv':args,'signal_sent_after_ready_seconds':.02,'pause_work_units':paused['session_work_units'],'phase':paused['active_phase'],'active_expansion':paused['active_expansion'],'pending_admission':paused['pending_admission'],'completed_work':final['session_work_units'],'exact_search_tasks_and_path_match':True,'elapsed_seconds':time.monotonic()-started,'pause_checkpoint_sha256':sha(path)})
    write_json(out/'signal-pauses.json',reports)


def fabrication(out,rec):
    custom=out/'custom'/'parts';destination=out/'custom'/'openscad-A.stl'
    rec.run('openscad-custom-A',['openscad','--export-format','binstl','-o',destination,custom/'A.scad'])
    source=audit_mesh(*read_stl(custom/'A.stl'));roundtrip=audit_mesh(*read_stl(destination));require(roundtrip['watertight'] and roundtrip['surface_components']==1 and abs(roundtrip['volume_mm3']-source['volume_mm3'])<1e-3 and roundtrip['bounds_mm']==source['bounds_mm'],'OpenSCAD A roundtrip mismatch')
    parts=[]
    for path in sorted((ROOT/'examples'/'exports').glob('*/*.stl'))+sorted(custom.glob('*.stl')):
        audit=audit_mesh(*read_stl(path));require(audit['watertight'] and audit['surface_components']==1 and audit['volume_mm3']>0,'serialized part audit failed: '+str(path));parts.append({'file':str(path.relative_to(ROOT)),'sha256':sha(path),'audit':audit})
    write_json(out/'fabrication.json',{'serialized_parts':parts,'count':len(parts),'new_custom_parts':4,'original_parts_rechecked':11,'openscad':{'source_audit':source,'roundtrip_audit':roundtrip,'same_bounds':True,'volume_difference_mm3':roundtrip['volume_mm3']-source['volume_mm3']},'physical_status':'digital validation only; no print or fit trial'})


def video_inspection(out,rec):
    from PIL import Image,ImageDraw
    from interlock_forge.render import CREAM,INK,font
    media=out/'custom'/'media';movie=media/'assembly.mp4';timeline=json.loads((media/'timeline.json').read_text())
    probe=json.loads(rec.run('ffprobe-custom',['ffprobe','-v','error','-show_streams','-show_format','-of','json',movie]).stdout);video=next(s for s in probe['streams'] if s['codec_type']=='video')
    frames=int(video['nb_frames']);require(frames==timeline['frames'] and [video['width'],video['height']]==[1100,760],'video/timeline mismatch')
    rec.run('full-decode-custom',['ffmpeg','-hide_banner','-v','error','-i',movie,'-f','null','-'])
    forward=[s for s in timeline['timeline'] if s['phase']=='disassembly'];first_remove=next(s for s in forward if s['move']['kind']=='remove');indices=[0,first_remove['start_frame']-1,first_remove['end_frame_exclusive']-1,forward[-2]['end_frame_exclusive']-1,round(frames*.7),frames-1]
    decoded=media/'decoded';decoded.mkdir();expr='+'.join('eq(n\\,'+str(i)+')' for i in indices)
    rec.run('decode-contact',['ffmpeg','-hide_banner','-v','error','-i',movie,'-vf','select='+expr,'-fps_mode','passthrough',decoded/'%02d.png'])
    paths=sorted(decoded.glob('*.png'));require(len(paths)==len(indices),'missing selected frames');sheet=Image.new('RGB',(1920,1044),CREAM);draw=ImageDraw.Draw(sheet);draw.text((24,22),'WORKSHOP RESTART / DECODED FILM FRAMES',font=font(28,True),fill=INK);cells=[]
    for index,(path,frame) in enumerate(zip(paths,indices)):
        im=Image.open(path).convert('RGB');cells.append({'frame':frame,'seconds':frame/timeline['fps'],'decoded_rgb_sha256':hashlib.sha256(im.tobytes()).hexdigest()});im=im.resize((640,442),Image.Resampling.LANCZOS);x=(index%3)*640;y=80+(index//3)*482;sheet.paste(im,(x,y));draw.text((x+24,y+446),f'FRAME {frame:03d} / {frame/timeline["fps"]:.2f} s',font=font(19,True),fill=INK)
    sheet.save(media/'film-contact.png')
    for path in paths:path.unlink()
    decoded.rmdir()
    write_json(out/'video-inspection.json',{'mp4_sha256':sha(movie),'codec':video['codec_name'],'size':[video['width'],video['height']],'frames':frames,'duration_seconds':float(video['duration']),'fps':video['r_frame_rate'],'full_decode_exit_code':0,'selected_decoded_frames':cells,'audio_streams':sum(s['codec_type']=='audio' for s in probe['streams'])})


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out-dir',default='evidence/v3/run');parser.add_argument('--render',action='store_true');parser.add_argument('--blender',action='store_true');parser.add_argument('--video',action='store_true');args=parser.parse_args()
    if (args.blender or args.video) and not args.render:parser.error('--blender/--video require --render')
    out=Path(args.out_dir).resolve();out.mkdir(parents=True,exist_ok=False);rec=Recorder(out)
    graph_matrix(out);recipe,solution,result=custom_cli(out,rec);signal_runs(out,rec,recipe,result);fabrication(out,rec)
    if args.render:
        render=['render',recipe,'--solution',solution,'--out-dir',out/'custom'/'media']
        if args.blender:render.append('--blender')
        if args.video:render.append('--video')
        rec.cli('render-custom',*render,timeout=300)
        if args.video:video_inspection(out,rec)
    versions={'python':sys.version,'platform':platform.platform(),'package':__version__}
    for tool,arguments in (('Blender',['blender','--version']),('OpenSCAD',['openscad','--version']),('FFmpeg',['ffmpeg','-version'])):
        run=rec.run(tool+'-version',arguments);versions[tool]=(run.stdout+run.stderr).splitlines()[0]
    write_json(out/'runtime.json',versions)
    checkpoints=list(out.rglob('*.gz'));largest=max(checkpoints,key=lambda p:p.stat().st_size)
    write_json(out/'summary.json',{'version':__version__,'status':'owner verification passed; independent review pending','original_designs':3,'custom_designs':1,'resume_frontier_tested':True,'signals_tested':['SIGINT','SIGTERM'],'graph_oracle_source':'tests/graph_oracle.py','largest_checkpoint':{'path':str(largest.relative_to(out)),'bytes':largest.stat().st_size,'sha256':sha(largest)},'checkpoint_count':len(checkpoints),'render':args.render,'blender':args.blender,'video':args.video,'physical_print_tested':False})
    print('V3 fresh evidence complete:',out,flush=True)


if __name__=='__main__':main()
