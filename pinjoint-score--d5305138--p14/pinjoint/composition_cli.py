"""CLI operations for saved clips and composition plans."""
import argparse
import copy
from pathlib import Path
from .score import load,save,ScoreError
from .composition import (extract_clip,validate_clip,validate_plan,init_plan,set_layer,compile_plan,
                           read_data,write_data,canonical_hash)
COMMANDS={'clip','clip-key','compose-init','layer','layer-delete','compose','plan-reopen'}


def add_parsers(sub):
    def output(p):p.add_argument('--out',required=True);p.add_argument('--force',action='store_true')
    c=sub.add_parser('clip',help='Extract reusable normalized target/root/rotation tracks')
    c.add_argument('score');c.add_argument('--start',type=float,default=0);c.add_argument('--end',type=float,required=True);c.add_argument('--tracks',nargs='+',required=True);c.add_argument('--fps',type=int);c.add_argument('--title');output(c)
    c=sub.add_parser('clip-key',help='Edit a local-time normalized goal or root/rotation key in a saved clip')
    c.add_argument('clip');c.add_argument('--track',required=True);c.add_argument('--time',type=float,required=True);c.add_argument('--value',nargs='+',type=float,required=True);c.add_argument('--curve',choices=['linear','smooth','smoother','hold'],default='smooth');output(c)
    c=sub.add_parser('compose-init',help='Start a self-contained performance from a frozen score pose')
    c.add_argument('score');c.add_argument('--duration',type=float,required=True);c.add_argument('--pose-time',type=float,default=0);c.add_argument('--title');c.add_argument('--contact-policy',choices=['reject','earlier','later'],default='reject');output(c)
    c=sub.add_parser('layer',help='Insert/update a named embedded clip, time map, blend and contact owner')
    c.add_argument('plan');c.add_argument('--name',required=True);c.add_argument('--clip')
    for name in ('at','duration','weight','fade-in','fade-out'):c.add_argument('--'+name,type=float)
    c.add_argument('--mode',choices=['replace','additive']);c.add_argument('--contacts',choices=['ignore','import']);c.add_argument('--hold',action=argparse.BooleanOptionalAction,default=None)
    c.add_argument('--map',nargs='+',dest='mapping');c.add_argument('--offset',nargs=2,type=float);output(c)
    c=sub.add_parser('layer-delete',help='Remove a named layer without changing other embedded clips')
    c.add_argument('plan');c.add_argument('--name',required=True);output(c)
    c=sub.add_parser('compose',help='Compile a layer plan to an ordinary score plus measured diagnostics')
    c.add_argument('plan');c.add_argument('--report',required=True);c.add_argument('--contact-policy',choices=['reject','earlier','later']);output(c)
    c=sub.add_parser('plan-reopen',help='Recover the editable embedded plan from a compiled/exported recipe')
    c.add_argument('score');output(c)


def run(args):
    cmd=args.command
    if cmd=='clip':value=extract_clip(load(args.score),args.start,args.end,args.tracks,args.fps,args.title)
    elif cmd=='clip-key':
        value=validate_clip(read_data(args.clip));channels=value['channels']
        keys=channels.get(args.track) if args.track in ('root','rotation') else channels['targets'].get(args.track)
        if keys is None:raise ScoreError(f'Clip does not own track {args.track}')
        if len(args.value)!=(1 if args.track=='rotation' else 2):raise ScoreError('rotation needs one angle; normalized target/root needs x y')
        key={'time':args.time,'value':args.value[0] if args.track=='rotation' else args.value,'curve':args.curve}
        keys[:]=sorted([k for k in keys if abs(k['time']-args.time)>1e-10]+[key],key=lambda k:k['time'])
        validate_clip(value)
    elif cmd=='compose-init':value=init_plan(load(args.score),args.duration,args.pose_time,args.title,args.contact_policy)
    elif cmd=='plan-reopen':
        score=load(args.score);value=score.get('composition_source')
        validate_plan(value)
        if canonical_hash(value)!=score.get('composition_sha256'):raise ScoreError('Embedded composition differs from its recorded hash')
    else:
        plan=validate_plan(read_data(args.plan))
        if cmd=='layer':
            clip=validate_clip(read_data(args.clip)) if args.clip else None
            changes={k:getattr(args,k) for k in ('at','duration','weight','fade_in','fade_out','mode','contacts','hold','offset')}
            if args.mapping:
                old=next((l for l in plan['layers'] if l['name']==args.name),None)
                mapping={n:n for n in clip['channels']['targets']} if clip else copy.deepcopy(old['mapping']) if old else {}
                for pair in args.mapping:
                    if '=' not in pair:raise ScoreError('--map entries must be source=destination')
                    src,dst=pair.split('=',1);mapping[src]=dst
                changes['mapping']=mapping
            value=set_layer(plan,args.name,clip,**changes)
        elif cmd=='layer-delete':
            if not any(l['name']==args.name for l in plan['layers']):raise ScoreError('Unknown layer name')
            plan['layers']=[l for l in plan['layers'] if l['name']!=args.name];value=validate_plan(plan)
        else:
            if args.contact_policy:plan['contact_policy']=args.contact_policy
            if Path(args.out).resolve()==Path(args.report).resolve():raise ScoreError('Score and report need different paths')
            if not args.force and (Path(args.out).exists() or Path(args.report).exists()):raise ScoreError('Score/report output exists; choose new paths or --force')
            score,report=compile_plan(plan)
            save(score,args.out,overwrite=args.force);write_data(report,args.report,args.force)
            return {'score':args.out,'report':args.report,'layers':len(plan['layers']),'frames':report['audit']['frame_count'],
                    'diagnostics_passed':report['diagnostics_passed'],'contact_conflicts':len(report['contact_conflicts']),
                    'unresolved_chain_samples':report['audit']['unresolved_chain_samples'],'max_endpoint_residual':report['max_endpoint_residual']}
    write_data(value,args.out,args.force)
    return {'saved':args.out,'schema':value['schema']}
