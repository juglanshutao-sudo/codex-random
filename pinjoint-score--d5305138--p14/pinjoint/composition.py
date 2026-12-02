"""Reusable normalized task clips, time/influence layers, discrete contact ownership.

Composition is compiled to an ordinary score before IK. No solved points are
blended. Plans and clips are self-contained; file paths are not dependencies.
"""
from __future__ import annotations
import copy, hashlib, json, math
from pathlib import Path
import numpy as np
from .score import ScoreError, validate, number, vector, _keys, interpolate, active_contacts, load, save
from .ik import rotate
from .engine import sample
from .audit import audit

CLIP='pinjoint-clip/v1';PLAN='pinjoint-composition/v1'


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def read_data(path):
    try:return json.loads(Path(path).read_text(encoding='utf-8'),parse_constant=lambda t:(_ for _ in ()).throw(ScoreError(f'Forbidden JSON number {t}')))
    except (OSError,json.JSONDecodeError) as e:raise ScoreError(f'Cannot read {path}: {e}') from e


def write_data(value,path,force=False):
    p=Path(path)
    if p.exists() and not force:raise ScoreError(f'{p} exists; use another path or --force')
    p.parent.mkdir(parents=True,exist_ok=True)
    data=json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    tmp=p.with_name(p.name+'.tmp');tmp.write_text(data,encoding='utf-8');tmp.replace(p)


def grid(duration,fps,events=()):
    return sorted({0.,float(duration),*(round(i/fps,12) for i in range(math.ceil(duration*fps)) if i/fps<duration),*(round(float(t),12) for t in events if 0<=t<=duration)})


def _key(t,value):return {'time':float(t),'value':value,'curve':'linear'}


def _normal(score,name,time,point=None):
    c=score['rig']['chains'][name];root=interpolate(score['tracks']['root'],time);angle=math.radians(interpolate(score['tracks']['rotation'],time))
    p=interpolate(score['tracks']['targets'][name],time) if point is None else point
    return ((rotate(np.asarray(p)-root,-angle)-c['anchor'])/sum(c['lengths'])).tolist()


def validate_clip(clip):
    if not isinstance(clip,dict) or clip.get('schema')!=CLIP:raise ScoreError(f'Expected {CLIP}')
    d=number(clip.get('duration'),'clip.duration')
    if not 0<d<=3600:raise ScoreError('clip.duration must be in (0,3600]')
    channels=clip.get('channels');rig=clip.get('rig')
    if not isinstance(channels,dict) or not isinstance(channels.get('targets'),dict) or not isinstance(rig,dict):raise ScoreError('clip.channels and rig are required')
    # Reuse the rigorously validated rig schema without importing solver state.
    mock={'schema':'pinjoint-score/v1','duration':d,'fps':24,'rig':rig,'tracks':{'root':[_key(0,[0,0])],'rotation':[_key(0,0)],'targets':{n:[_key(0,[0,0])] for n in rig.get('chains',{})}}}
    validate(mock)
    if not channels['targets'] and not any(k in channels for k in ('root','rotation')):raise ScoreError('clip must own at least one track')
    for name,keys in channels['targets'].items():
        if name not in rig['chains']:raise ScoreError(f'clip target {name} has no source chain')
        _keys(keys,'clip.'+name,d,2)
    for name,dim in (('root',2),('rotation',1)):
        if name in channels:_keys(channels[name],'clip.'+name,d,dim)
    for name,keys in [*channels['targets'].items(),*((n,channels[n]) for n in ('root','rotation') if n in channels)]:
        if abs(keys[-1]['time']-d)>1e-9:raise ScoreError(f'clip.{name}: final key must equal clip duration')
    if not isinstance(clip.get('contacts',[]),list):raise ScoreError('clip.contacts must be a list')
    for i,c in enumerate(clip.get('contacts',[])):
        if not isinstance(c,dict) or c.get('chain') not in channels['targets']:raise ScoreError('clip contact must belong to a selected target track')
        a,b=number(c.get('start'),'contact.start'),number(c.get('end'),'contact.end')
        if not 0<=a<b<=d:raise ScoreError('clip contact interval outside clip')
        vector(c.get('anchor_normalized'),'contact.anchor_normalized')
        for old in clip['contacts'][:i]:
            if old['chain']==c['chain'] and max(old['start'],a)<min(old['end'],b):raise ScoreError('Overlapping clip contacts')
    return clip


def extract_clip(score,start,end,tracks,fps=None,title=None):
    validate(score);start=number(start,'start');end=number(end,'end')
    if not 0<=start<end<=score['duration']:raise ScoreError('clip range must satisfy 0 <= start < end <= score duration')
    fps=score['fps'] if fps is None else fps
    if not isinstance(fps,int) or isinstance(fps,bool) or not 1<=fps<=120:raise ScoreError('clip fps must be integer 1–120')
    allowed={'root','rotation',*score['rig']['chains']}
    if not tracks or len(set(tracks))!=len(tracks) or not set(tracks)<=allowed:raise ScoreError('Select unique root, rotation or chain tracks')
    d=end-start;events=[]
    for keys in [score['tracks']['root'],score['tracks']['rotation'],*score['tracks']['targets'].values()]:events.extend(k['time']-start for k in keys)
    for c in score.get('contacts',[]):events.extend([c['start']-start,c['end']-start])
    times=grid(d,fps,events);r0=np.asarray(interpolate(score['tracks']['root'],start));a0=interpolate(score['tracks']['rotation'],start);unit=score['rig'].get('torso_height',.82)
    channels={'targets':{n:[_key(t,_normal(score,n,start+t)) for t in times] for n in tracks if n not in ('root','rotation')}}
    if 'root' in tracks:channels['root']=[_key(t,(rotate(np.asarray(interpolate(score['tracks']['root'],start+t))-r0,-math.radians(a0))/unit).tolist()) for t in times]
    if 'rotation' in tracks:channels['rotation']=[_key(t,interpolate(score['tracks']['rotation'],start+t)-a0) for t in times]
    contacts=[]
    for c in score.get('contacts',[]):
        a,b=max(start,c['start']),min(end,c['end'])
        if c['chain'] in channels['targets'] and a<b:contacts.append({'chain':c['chain'],'start':a-start,'end':b-start,'anchor_normalized':_normal(score,c['chain'],a,c['point']),'label':c.get('label','contact')})
    clip={'schema':CLIP,'title':title or score.get('title','Gesture'),'duration':d,'sample_fps':fps,'rig':copy.deepcopy(score['rig']),
          'channels':channels,'contacts':contacts,'source':{'score_sha256':canonical_hash(score),'range':[start,end],'reference_root':r0.tolist(),'reference_rotation':a0},
          'coordinates':'targets: anchor-relative torso coordinates / total chain length; root: initial torso-frame displacement / torso height; rotation: degrees from excerpt start'}
    return validate_clip(clip)


def init_plan(score,duration,pose_time=0,title=None,contact_policy='reject'):
    validate(score);number(pose_time,'pose_time');number(duration,'duration')
    if not 0<=pose_time<=score['duration']:raise ScoreError('pose_time outside source score')
    base=copy.deepcopy(score)
    for key in ('composition_source','composition_sha256','composition_info'):base.pop(key,None)
    base['duration']=duration;base['title']=title or 'A new paper performance'
    base['tracks']={'root':[_key(0,interpolate(score['tracks']['root'],pose_time)),_key(duration,interpolate(score['tracks']['root'],pose_time))],
                    'rotation':[_key(0,interpolate(score['tracks']['rotation'],pose_time)),_key(duration,interpolate(score['tracks']['rotation'],pose_time))],
                    'targets':{n:[_key(0,interpolate(k,pose_time)),_key(duration,interpolate(k,pose_time))] for n,k in score['tracks']['targets'].items()}}
    base['contacts']=[{**copy.deepcopy(c),'start':0,'end':duration} for c in active_contacts(score,pose_time).values()]
    base['cues']=[{'time':0,'label':'Ready'}]
    return validate_plan({'schema':PLAN,'base':base,'layers':[],'contact_policy':contact_policy})


def validate_plan(plan):
    if not isinstance(plan,dict) or plan.get('schema')!=PLAN:raise ScoreError(f'Expected {PLAN}')
    base=validate(plan.get('base'));d=base['duration']
    if any(k in base for k in ('composition_source','composition_sha256')):raise ScoreError('Composition base cannot recursively contain a composition')
    if plan.get('contact_policy') not in ('reject','earlier','later'):raise ScoreError('contact_policy must be reject, earlier or later')
    if not isinstance(plan.get('layers'),list):raise ScoreError('layers must be a list')
    names=set()
    for layer in plan['layers']:
        if not isinstance(layer,dict) or not isinstance(layer.get('name'),str) or not layer['name'] or layer['name'] in names:raise ScoreError('Every layer needs a unique name')
        names.add(layer['name']);clip=validate_clip(layer.get('clip'))
        at=number(layer.get('at'),'layer.at');dur=number(layer.get('duration'),'layer.duration');weight=number(layer.get('weight'),'layer.weight')
        fi=number(layer.get('fade_in'),'layer.fade_in');fo=number(layer.get('fade_out'),'layer.fade_out')
        if not 0<=at<at+dur<=d or not 0<=weight<=1 or fi<0 or fo<0 or fi+fo>dur:raise ScoreError('Invalid layer interval, weight or fades')
        if not isinstance(layer.get('hold'),bool) or (layer['hold'] and fo!=0):raise ScoreError('hold requires boolean true/false and zero fade_out')
        if layer.get('mode') not in ('replace','additive') or layer.get('contacts') not in ('ignore','import'):raise ScoreError('Invalid layer mode/contact ownership')
        vector(layer.get('offset'),'layer.offset')
        mapping=layer.get('mapping')
        if not isinstance(mapping,dict) or set(mapping)!=set(clip['channels']['targets']):raise ScoreError('Mapping must name every selected clip chain once')
        if any(not isinstance(n,str) for n in mapping.values()) or len(set(mapping.values()))!=len(mapping):raise ScoreError('Mapping destinations must be unique chain names')
        for src,dst in mapping.items():
            if dst not in base['rig']['chains'] or len(base['rig']['chains'][dst]['lengths'])!=len(clip['rig']['chains'][src]['lengths']):raise ScoreError(f'Incompatible chain mapping {src} -> {dst}; link counts must match')
    return plan


def set_layer(plan,name,clip=None,**changes):
    result=copy.deepcopy(plan);existing=next((x for x in result['layers'] if x['name']==name),None)
    if existing is None:
        if clip is None:raise ScoreError('A new layer requires --clip')
        existing={'name':name,'clip':copy.deepcopy(clip),'at':0.,'duration':clip['duration'],'weight':1.,'fade_in':0.,'fade_out':0.,'mode':'replace','contacts':'ignore','hold':False,'offset':[0.,0.],
                  'mapping':{n:n for n in clip['channels']['targets']}}
        result['layers'].append(existing)
    elif clip is not None:
        existing['clip']=copy.deepcopy(clip);existing['mapping']={n:n for n in clip['channels']['targets']}
    existing.update({k:v for k,v in changes.items() if v is not None})
    return validate_plan(result)


def influence(layer,t):
    a=layer['at'];b=a+layer['duration']
    if t<a or (t>=b and not layer['hold']):return None,0.
    u=min(1,max(0,(t-a)/layer['duration']));w=layer['weight']
    def smooth(x):return x*x*(3-2*x)
    if layer['fade_in']>0:w*=smooth(min(1,max(0,(t-a)/layer['fade_in'])))
    if layer['fade_out']>0:w*=smooth(min(1,max(0,(b-t)/layer['fade_out'])))
    return u*layer['clip']['duration'],w


def resolve_tasks(plan,t):
    base=plan['base'];br=np.asarray(interpolate(base['tracks']['root'],t));ba=interpolate(base['tracks']['rotation'],t)
    root=br.copy();angle=ba;unit=base['rig'].get('torso_height',.82);weights={}
    for layer in plan['layers']:
        ct,w=influence(layer,t);weights[layer['name']]=w
        if w==0:continue
        channels=layer['clip']['channels'];at=layer['at'];ref_r=np.asarray(interpolate(base['tracks']['root'],at));ref_a=interpolate(base['tracks']['rotation'],at)
        if 'root' in channels:
            delta=rotate(np.asarray(interpolate(channels['root'],ct))*unit,math.radians(ref_a))+layer['offset']
            root=(1-w)*root+w*(ref_r+delta) if layer['mode']=='replace' else root+w*delta
        if 'rotation' in channels:
            delta=interpolate(channels['rotation'],ct)
            angle=(1-w)*angle+w*(ref_a+delta) if layer['mode']=='replace' else angle+w*delta
    normals={n:np.asarray(_normal(base,n,t)) for n in base['rig']['chains']}
    for layer in plan['layers']:
        ct,w=influence(layer,t)
        if w==0:continue
        for src,dst in layer['mapping'].items():
            keys=layer['clip']['channels']['targets'][src];u=np.asarray(interpolate(keys,ct))
            if layer['mode']=='replace':normals[dst]=(1-w)*normals[dst]+w*u
            else:normals[dst]=normals[dst]+w*(u-np.asarray(keys[0]['value']))
    targets={n:(root+rotate(np.asarray(c['anchor'])+sum(c['lengths'])*normals[n],math.radians(angle))).tolist() for n,c in base['rig']['chains'].items()}
    return {'root':root.tolist(),'rotation':float(angle),'targets':targets,'weights':weights}


def contact_schedule(plan):
    base=plan['base'];duration=base['duration'];candidates={};owners={};cuts={0.,duration};conflicts=[]
    for c in base.get('contacts',[]):cuts.update((c['start'],c['end']))
    for index,layer in enumerate(plan['layers']):
        if layer['contacts']!='import' or layer['weight']==0:continue
        end=duration if layer['hold'] else layer['at']+layer['duration'];owners[index]=(layer['at'],end,set(layer['mapping'].values()))
        cuts.update((layer['at'],end));candidates[index]=[]
        for contact in layer['clip'].get('contacts',[]):
            a=layer['at']+layer['duration']*contact['start']/layer['clip']['duration']
            b=layer['at']+layer['duration']*contact['end']/layer['clip']['duration']
            if layer['hold'] and abs(contact['end']-layer['clip']['duration'])<1e-9:b=duration
            dst=layer['mapping'][contact['chain']];rig=base['rig']['chains'][dst];task=resolve_tasks(plan,a)
            p=(np.asarray(task['root'])+rotate(np.asarray(rig['anchor'])+sum(rig['lengths'])*np.asarray(contact['anchor_normalized']),math.radians(task['rotation']))).tolist()
            candidates[index].append({'chain':dst,'start':a,'end':b,'point':p,'label':layer['name']+': '+contact.get('label','contact'),'owner':layer['name']})
            cuts.update((a,b))
    result=[];cuts=sorted(cuts)
    for a,b in zip(cuts,cuts[1:]):
        mid=(a+b)/2
        for name in base['rig']['chains']:
            active=[i for i,(start,end,tracks) in owners.items() if start<=mid<end and name in tracks]
            if not active:
                chosen=next((c for c in base.get('contacts',[]) if c['chain']==name and c['start']<=mid<c['end']),None)
            else:
                states=[next((c for c in candidates[i] if c['chain']==name and c['start']<=mid<c['end']),None) for i in active]
                def equivalent(x,y):return (x is None and y is None) or (x is not None and y is not None and math.dist(x['point'],y['point'])<=1e-8)
                differing=any(not equivalent(states[0],state) for state in states[1:])
                if differing:
                    points=[s['point'] for s in states if s is not None];separation=max((math.dist(x,y) for x in points for y in points),default=0.)
                    record={'chain':name,'start':a,'end':b,'owners':[plan['layers'][i]['name'] for i in active],
                            'states':[{'locked':s is not None,'point':s['point'] if s else None} for s in states],
                            'max_anchor_separation':separation,'policy':plan['contact_policy']}
                    if plan['contact_policy']=='reject':raise ScoreError(f"Contact ownership conflict on {name} in [{a:g},{b:g}): {', '.join(record['owners'])}; choose earlier/later explicitly or revise clips")
                    record['selected_owner']=plan['layers'][active[0 if plan['contact_policy']=='earlier' else -1]]['name'];conflicts.append(record)
                chosen=states[-1] if plan['contact_policy']=='later' else states[0]
            if chosen:
                previous=next((c for c in reversed(result) if c['chain']==name and abs(c['end']-a)<1e-10 and math.dist(c['point'],chosen['point'])<1e-10 and c.get('owner','base')==chosen.get('owner','base')),None)
                if previous:previous['end']=b
                else:result.append({**copy.deepcopy(chosen),'start':a,'end':b})
    return sorted(result,key=lambda c:(c['start'],c['chain'])),conflicts,cuts


def compile_plan(plan):
    validate_plan(plan);base=plan['base'];contacts,conflicts,cuts=contact_schedule(plan);events=list(cuts)
    for layer in plan['layers']:
        events.extend((layer['at'],layer['at']+layer['duration'],layer['at']+layer['fade_in'],layer['at']+layer['duration']-layer['fade_out']))
        keys=[*layer['clip']['channels']['targets'].values(),*(layer['clip']['channels'][n] for n in ('root','rotation') if n in layer['clip']['channels'])]
        events.extend(layer['at']+layer['duration']*k['time']/layer['clip']['duration'] for track in keys for k in track)
    times=grid(base['duration'],base['fps'],events);resolved=[resolve_tasks(plan,t) for t in times]
    score=copy.deepcopy(base);score['contacts']=contacts
    score['tracks']={'root':[_key(t,r['root']) for t,r in zip(times,resolved)],'rotation':[_key(t,r['rotation']) for t,r in zip(times,resolved)],
                     'targets':{n:[_key(t,r['targets'][n]) for t,r in zip(times,resolved)] for n in base['rig']['chains']}}
    score['cues']=[{'time':0,'label':'Ready'}]+[{'time':l['at'],'label':l['name']} for l in plan['layers']]
    score['cues'].sort(key=lambda c:c['time'])
    score['composition_source']=copy.deepcopy(plan);score['composition_sha256']=canonical_hash(plan)
    score['composition_info']={'bake_fps':base['fps'],'bake_key_count':len(times),'target_space':'anchor-relative, length-normalized','contact_policy':plan['contact_policy']}
    validate(score);frames=sample(score);geometry=audit(score,frames)
    report={'schema':'pinjoint-composition-report/v1','plan_sha256':score['composition_sha256'],'bake_keys':len(times),'fps':base['fps'],
       'layers':[{'name':l['name'],'clip_sha256':canonical_hash(l['clip']),'source':l['clip'].get('source',{}),'at':l['at'],'duration':l['duration'],'weight':l['weight'],'mapping':l['mapping'],'mode':l['mode'],'contacts':l['contacts'],'hold':l['hold']} for l in plan['layers']],
       'contact_conflicts':conflicts,'contact_intervals':contacts,'audit':geometry,
       'max_endpoint_residual':max(c['residual'] for f in frames for c in f['chains'].values()),
       'max_authored_target_residual':max(c['authored_residual'] for f in frames for c in f['chains'].values()),
       'contact_conflict_frames':sum(f['contact']['status']=='contact_conflict' for f in frames),
       'weight_ranges':{l['name']:[min(r['weights'][l['name']] for r in resolved),max(r['weights'][l['name']] for r in resolved)] for l in plan['layers']},
       'diagnostics_passed':geometry['passed'] and geometry['unresolved_chain_samples']==0 and not conflicts,
       'interpretation':'Targets are blended before rigid IK. Contact conflicts are explicit discrete choices. Baked task tracks are an approximation between sample/event times; no global feasibility proof.'}
    return score,report
