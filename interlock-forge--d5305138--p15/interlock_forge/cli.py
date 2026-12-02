"""Reopenable recipe authoring and audited disassembly workflow."""
import argparse
import copy
from contextlib import contextmanager
import json
from pathlib import Path
import signal
import subprocess
import sys
from . import __version__
from .model import COLOURS,load_recipe,make_recipe,revised,validate_recipe,write_json
from .solver import analyse
from .validator import validate_trace
from .exporter import export_bundle
from .mesh import audit_mesh,read_stl
from .search import SearchSession

def _fresh(path):
    path=Path(path)
    if path.exists():raise ValueError(f'refusing to overwrite {path}; choose a new destination')
    return path

def _json(path):return json.loads(Path(path).read_text())

def _cell(value):
    try:c=tuple(int(x) for x in value.split(','))
    except ValueError:raise ValueError(f'cell must be X,Y,Z integers: {value}') from None
    if len(c)!=3:raise ValueError(f'cell must be X,Y,Z integers: {value}')
    return list(c)

def _limits(a):return dict(max_nodes=a.nodes,max_states=a.states,max_depth=a.depth,radius=a.radius,max_seconds=a.seconds,max_group=a.max_group,max_work=a.work)

@contextmanager
def _pause_signals(enabled):
    requested={'signal':None};previous={}
    def handler(number,frame):requested['signal']=signal.Signals(number).name
    if enabled:
        for name in ('SIGINT','SIGTERM'):
            if hasattr(signal,name):
                number=getattr(signal,name);previous[number]=signal.getsignal(number);signal.signal(number,handler)
    try:yield requested
    finally:
        for number,handler_before in previous.items():signal.signal(number,handler_before)

def _separate_outputs(recipe,solution,checkpoint):
    paths=[Path(recipe).resolve(),Path(solution).resolve()]
    if checkpoint is not None:paths.append(Path(checkpoint).resolve())
    if len(set(paths))!=len(paths):raise ValueError('recipe, solution and checkpoint must have different paths')

def _run_session(session,checkpoint,pause_after):
    if pause_after is not None and checkpoint is None:raise ValueError('--pause-after requires --checkpoint to preserve the frontier')
    with _pause_signals(checkpoint is not None) as request:
        if checkpoint:print(f'Search ready / {session.mode} / checkpoint {checkpoint}',flush=True)
        result=session.run(pause_after=pause_after,stop_requested=lambda:request['signal'] is not None)
        if checkpoint:result['checkpoint']=session.save(checkpoint)
        if request['signal']:result['pause_signal']=request['signal']
    return result

def _store_search_result(recipe,path,result,out):
    if result['status']=='solved':
        result['validation']=validate_trace(recipe,result)
        if not result['validation']['valid']:raise ValueError('search certificate failed independent validation')
    write_json(out,result)
    recipe['analysis']={'recipe_hash':recipe['fingerprint'],'status':result['status'],'solution_path':str(out),'targets_met':result.get('targets_met')}
    if 'checkpoint' in result:recipe['analysis']['checkpoint_path']=result['checkpoint']['path']
    write_json(path,recipe);print(_summary(result));print(f'Certificate: {out}')

def _summary(result):
    if result['status']!='solved':return f"unknown / {result['reason']} / {result.get('active_phase','search')} / expanded {result['expanded']}, discovered {result['discovered']} / total work {result.get('session_work_units','?')} / resumable={result.get('resumable',False)}"
    metrics=result['metrics'];fr=result.get('first_release',{})
    return f"solved / key {metrics['removal_order'][0]} / levels {'.'.join(map(str,metrics['level_profile']))} / first minimum {fr.get('minimum_level')} (proven={fr.get('minimum_proven')}) / strict recursive prefix {metrics['recursive_prefix_depth']} / targets={result.get('targets_met')} / expanded {result['expanded']}"

def _edit(recipe,args):
    def change(r):
        for pid in args.new_piece or []:
            if any(p['id']==pid for p in r['pieces']):raise ValueError(f'piece already exists: {pid}')
            r['pieces'].append({'id':pid,'colour':COLOURS[len(r['pieces'])%len(COLOURS)],'cells':[]})
        def find(pid):
            for p in r['pieces']:
                if p['id']==pid:return p
            raise ValueError(f'unknown piece: {pid}')
        for pid,c in args.remove or []:
            cell=_cell(c)
            if cell not in find(pid)['cells']:raise ValueError(f'cannot remove {c} from {pid}: not present')
            find(pid)['cells'].remove(cell)
        for c,src,dst in args.transfer or []:
            cell=_cell(c)
            if src==dst:raise ValueError('transfer requires different source and destination pieces')
            if cell not in find(src)['cells']:raise ValueError(f'cannot transfer {c} from {src}: not present')
            find(src)['cells'].remove(cell);find(dst)['cells'].append(cell)
        for pid,c in args.add or []:find(pid)['cells'].append(_cell(c))
        for old,new in args.rename or []:
            if any(p['id']==new for p in r['pieces']):raise ValueError(f'piece already exists: {new}')
            find(old)['id']=new
            if r['goals'].get('first_key')==old:r['goals']['first_key']=new
            if 'removal_order' in r['goals']:r['goals']['removal_order']=[new if p==old else p for p in r['goals']['removal_order']]
        for pid,colour in args.colour or []:find(pid)['colour']=colour
        if args.pitch is not None:r['manufacturing']['pitch_mm']=args.pitch
        if args.inset is not None:r['manufacturing']['inset_mm']=args.inset
        if args.title is not None:r['title']=args.title
    return revised(recipe,change,args.note or 'edit geometry / appearance / manufacturing')

def parser():
    p=argparse.ArgumentParser(prog='interlock-forge',description='Connected voxel joinery: author, solve, verify, manufacture and render.');p.add_argument('--version',action='version',version=__version__);sub=p.add_subparsers(dest='command',required=True)
    q=sub.add_parser('init',help='start with an authored design or an editable slab partition');q.add_argument('output');q.add_argument('--preset',choices=('apprentice','paired-slide','changed-key'),default='paired-slide');q.add_argument('--size',type=int);q.add_argument('--pieces',type=int,default=3);q.add_argument('--title')
    q=sub.add_parser('import',help='validate externally edited JSON and compute its content fingerprint');q.add_argument('input');q.add_argument('output')
    q=sub.add_parser('inspect',help='inspect identity, dimensions, goals and optional voxel layers');q.add_argument('recipe');q.add_argument('--slices',action='store_true')
    q=sub.add_parser('edit',help='atomically edit a design; invalid transactions leave the original intact');q.add_argument('recipe');q.add_argument('-o','--output');q.add_argument('--add',nargs=2,action='append',metavar=('PIECE','X,Y,Z'));q.add_argument('--remove',nargs=2,action='append',metavar=('PIECE','X,Y,Z'));q.add_argument('--transfer',nargs=3,action='append',metavar=('X,Y,Z','FROM','TO'));q.add_argument('--new-piece',action='append');q.add_argument('--rename',nargs=2,action='append',metavar=('OLD','NEW'));q.add_argument('--colour',nargs=2,action='append',metavar=('PIECE','#RRGGBB'));q.add_argument('--pitch',type=float);q.add_argument('--inset',type=float);q.add_argument('--title');q.add_argument('--note')
    q=sub.add_parser('revise',help='branch a recipe and revise its design objectives');q.add_argument('recipe');q.add_argument('output');q.add_argument('--title');q.add_argument('--note');q.add_argument('--first-key');q.add_argument('--order');q.add_argument('--min-level',type=int);q.add_argument('--recursive-depth',type=int)
    def budget(q):
        q.add_argument('--nodes',type=int,default=50000);q.add_argument('--states',type=int,default=100000);q.add_argument('--depth',type=int,default=40);q.add_argument('--radius',type=int,default=6);q.add_argument('--seconds',type=float,default=30);q.add_argument('--max-group',type=int);q.add_argument('--work',type=int,default=5000000,help='cumulative atomic search work allowance')
    q=sub.add_parser('solve',help='bounded resumable BFS; resource exhaustion remains unknown');q.add_argument('recipe');q.add_argument('-o','--output');q.add_argument('--checkpoint',help='new gzip checkpoint destination; enables safe signal pause');q.add_argument('--pause-after',type=int,help='pause after this many atomic work units in this invocation');budget(q)
    q=sub.add_parser('resume',help='continue the stored frontier; additions increase cumulative resource allowances');q.add_argument('recipe');q.add_argument('checkpoint');q.add_argument('-o','--output');q.add_argument('--checkpoint-out',help='save a branch to a new checkpoint, otherwise atomically update the input');q.add_argument('--add-nodes',type=int,default=0);q.add_argument('--add-states',type=int,default=0);q.add_argument('--add-work',type=int,default=0);q.add_argument('--add-seconds',type=float,default=0);q.add_argument('--pause-after',type=int);q.add_argument('--depth',type=int,help='assert the saved depth; changing it is incompatible');q.add_argument('--radius',type=int,help='assert the saved radius; changing it is incompatible');q.add_argument('--max-group',type=int,help='assert the saved group-size bound');q.add_argument('--checkpoint-max-mib',type=int,default=512)
    q=sub.add_parser('checkpoint-info',help='validate and inspect a checkpoint without advancing or saving');q.add_argument('checkpoint');q.add_argument('--checkpoint-max-mib',type=int,default=512)
    q=sub.add_parser('compare',help='solve multiple designs under identical budgets');q.add_argument('recipes',nargs='+');q.add_argument('-o','--output');budget(q)
    q=sub.add_parser('validate',help='independently sweep every motion substep and reverse assembly');q.add_argument('recipe');q.add_argument('solution');q.add_argument('-o','--output')
    q=sub.add_parser('export',help='write audited STL/SCAD with dimensions and tolerances');q.add_argument('recipe');q.add_argument('--solution');q.add_argument('--out-dir',required=True);q.add_argument('--geometry-only',action='store_true')
    q=sub.add_parser('mesh-check',help='audit a serialized binary STL independently');q.add_argument('stl')
    q=sub.add_parser('render',help='render exact geometry, numbered atlas and optional offline film');q.add_argument('recipe');q.add_argument('--solution',required=True);q.add_argument('--out-dir',required=True);q.add_argument('--video',action='store_true');q.add_argument('--blender',action='store_true');q.add_argument('--fps',type=int,default=12)
    return p

def main(argv=None):
    a=parser().parse_args(argv)
    try:
        if a.command=='init':
            out=_fresh(a.output)
            if a.size is not None:
                if not 2<=a.size<=12 or not 2<=a.pieces<=min(8,a.size):raise ValueError('--size must be 2..12, with 2..min(8,size) pieces')
                parts={chr(65+i):[] for i in range(a.pieces)}
                for x in range(a.size):
                    for y in range(a.size):
                        for z in range(a.size):parts[chr(65+min(a.pieces-1,x*a.pieces//a.size))].append((x,y,z))
                r=make_recipe(parts,a.title or 'Editable slab study')
            else:
                r=load_recipe(Path(__file__).parent/'presets'/f'{a.preset}.json')
                if a.title:r['title']=a.title;r=validate_recipe(r,False)
            write_json(out,r);print(f'Created {out} / {r["fingerprint"]}')
        elif a.command=='import':
            out=_fresh(a.output);r=validate_recipe(_json(a.input),False);r.pop('analysis',None);write_json(out,r);print(f'Imported {out} / {r["fingerprint"]}')
        elif a.command=='inspect':
            r=load_recipe(a.recipe);lo=[min(c[k] for c in r['outline']) for k in range(3)];hi=[max(c[k] for c in r['outline'])+1 for k in range(3)];pitch=r['manufacturing']['pitch_mm'];ext=[hi[k]-lo[k] for k in range(3)]
            print(f"{r['title']} / revision {r['revision']}\n{len(r['outline'])} voxels / lattice {ext} / nominal mm {[x*pitch for x in ext]}\nGoals: {json.dumps(r['goals'])}\nManufacturing: {json.dumps(r['manufacturing'])}\nFingerprint: {r['fingerprint']}")
            for piece in r['pieces']:print(f"  {piece['id']}: {len(piece['cells'])} voxels / {piece['colour']}")
            if a.slices:
                cells={tuple(c):p['id'] for p in r['pieces'] for c in p['cells']}
                for z in range(lo[2],hi[2]):
                    print(f'\nZ={z} (X increases right, Y increases upward)')
                    for y in reversed(range(lo[1],hi[1])):print(' '.join(cells.get((x,y,z),'.') for x in range(lo[0],hi[0])))
        elif a.command=='edit':
            r=_edit(load_recipe(a.recipe),a);out=Path(a.output or a.recipe)
            if a.output and out.resolve()!=Path(a.recipe).resolve():_fresh(out)
            write_json(out,r);print(f"Saved {out} / revision {r['revision']} / {r['fingerprint']}")
        elif a.command=='revise':
            out=_fresh(a.output);r=load_recipe(a.recipe)
            def change(v):
                if a.title is not None:v['title']=a.title
                if a.first_key is not None:v['goals']['first_key']=None if a.first_key.lower()=='any' else a.first_key
                if a.order is not None:v['goals']['removal_order']=[x.strip() for x in a.order.split(',') if x.strip()]
                if a.min_level is not None:v['goals']['min_first_level']=a.min_level
                if a.recursive_depth is not None:v['goals']['recursive_depth']=a.recursive_depth
            r=revised(r,change,a.note or 'branch design objectives');write_json(out,r);print(f"Branched {out} / revision {r['revision']} / {r['fingerprint']}")
        elif a.command=='solve':
            r=load_recipe(a.recipe);out=Path(a.output or Path(a.recipe).with_suffix('.solution.json'));_separate_outputs(a.recipe,out,a.checkpoint)
            if a.checkpoint:_fresh(a.checkpoint)
            session=SearchSession(r,**_limits(a));result=_run_session(session,a.checkpoint,a.pause_after);_store_search_result(r,a.recipe,result,out)
        elif a.command=='resume':
            r=load_recipe(a.recipe);out=Path(a.output or Path(a.recipe).with_suffix('.solution.json'));checkpoint=Path(a.checkpoint_out or a.checkpoint);_separate_outputs(a.recipe,out,checkpoint)
            _separate_outputs(a.recipe,out,a.checkpoint)
            if checkpoint.resolve()!=Path(a.checkpoint).resolve():_fresh(checkpoint)
            config={k:v for k,v in {'max_depth':a.depth,'radius':a.radius,'max_group':a.max_group}.items() if v is not None}
            session=SearchSession.load(a.checkpoint,r,expected_config=config,max_raw_bytes=a.checkpoint_max_mib*1024*1024)
            if session.mode!='analysis':raise ValueError('CLI resume requires an analysis checkpoint; use SearchSession for a single-task checkpoint')
            session.extend(add_nodes=a.add_nodes,add_states=a.add_states,add_work=a.add_work,add_seconds=a.add_seconds);result=_run_session(session,checkpoint,a.pause_after);_store_search_result(r,a.recipe,result,out)
        elif a.command=='checkpoint-info':
            session=SearchSession.load(a.checkpoint,max_raw_bytes=a.checkpoint_max_mib*1024*1024);result=session.result();print(json.dumps({'version':__version__,'recipe_hash':session.recipe['fingerprint'],'title':session.recipe['title'],'mode':session.mode,'problem':session.problem,'allowances':session.limits,'status':result['status'],'reason':result['reason'],'finished':result['finished'],'active_phase':result['active_phase'],'search_work_units':session.work_units,'search_seconds':session.elapsed_search_seconds,'tasks':result['search_tasks'],'runtime':session.runtime,'loaded_file_sha256':session.loaded_file_sha256,'checksum_scope':'accidental damage detection; no authentication against deliberately resealed search history'},indent=2))
        elif a.command=='compare':
            results=[]
            for path in a.recipes:
                r=load_recipe(path);result=analyse(r,**_limits(a));print(f'{path}: {_summary(result)}');results.append({'recipe':str(path),'recipe_hash':r['fingerprint'],'status':result['status'],'reason':result['reason'],'first_release':result['first_release'],'metrics':result.get('metrics'),'targets_met':result.get('targets_met'),'expanded':result['expanded'],'discovered':result['discovered'],'bounds':result['bounds']})
            if a.output:write_json(a.output,{'schema':1,'comparisons':results})
        elif a.command=='validate':
            result=validate_trace(load_recipe(a.recipe),_json(a.solution));print(json.dumps(result,indent=2))
            if a.output:write_json(a.output,result)
            return 0 if result['valid'] else 1
        elif a.command=='export':
            result=export_bundle(load_recipe(a.recipe),_json(a.solution) if a.solution else None,a.out_dir,a.geometry_only);print(f"Exported {len(result['parts'])} closed parts to {a.out_dir}; motion certified={result['motion_certified']}; gap={result['nominal_interface_gap_mm']} mm")
        elif a.command=='mesh-check':
            result=audit_mesh(*read_stl(a.stl));print(json.dumps(result,indent=2));return 0 if result['watertight'] and result['surface_components']==1 and result['volume_mm3']>0 else 1
        elif a.command=='render':
            from .render import render_publication
            result=render_publication(load_recipe(a.recipe),_json(a.solution),a.out_dir,video=a.video,blender=a.blender,fps=a.fps);print(f"Rendered {a.out_dir}: {', '.join(result['assets'])}")
        return 0
    except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError) as e:
        print(f'Interlock Forge: {e}',file=sys.stderr);return 2
