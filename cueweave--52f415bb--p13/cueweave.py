"""Offline interactive-score rehearsal. Beat coordinates are exact fractions."""
from fractions import Fraction as F
from math import ceil


def earliest(origin, length, gates, requested, pickup):
    threshold = requested + pickup
    return min(origin + gate + max(0, ceil(F(threshold - origin - gate) / length)) * length
               for gate in gates)


import argparse
from collections import deque
import csv
import json
from pathlib import Path
import tempfile
from score import validate


class Conductor:
    def __init__(self, sections, routes, start):
        self.sections, self.routes = sections, routes
        self.current, self.origin = start, F(0)
        self.planned = None
        self.deferred = None
        self.entries = [(F(0), start, 0)]
        self.pickups = []
        self.log = []
        self.event(0, 'enter', 0, section=start)

    def event(self, at, kind, request, **details):
        self.log.append(dict(at=at, kind=kind, request=request, **details))

    def propose(self, now, command):
        at, rid, target = command
        p = self.planned
        if p and p['phase'] == 'locked':
            if self.deferred:
                self.event(now,'superseded_deferred',self.deferred[1],by=rid)
            self.deferred = command
            self.event(now,'deferred',rid,target=target,after=p['request'])
            return
        if p and p['target'] == target:
            self.event(now,'already_planned',rid,target=target,under=p['request'])
            return
        if p:
            self.event(now,'cancelled',p['request'],by=rid)
            self.planned = None
        if target == self.current:
            self.event(now,'current',rid,section=target)
            return
        gates = self.routes.get((self.current,target))
        if gates is None:
            self.event(now,'no_route',rid,source=self.current,target=target)
            return
        source = self.sections[self.current]
        pickup = self.sections[target]['pickup']
        downbeat = earliest(self.origin,source['length'],gates,now,pickup)
        self.planned = dict(target=target,request=rid,start=downbeat-pickup,enter=downbeat,phase='waiting')
        self.event(now,'plan',rid,source=self.current,target=target,start=downbeat-pickup,enter=downbeat,
                   latency=downbeat-at,gate=(downbeat-self.origin)%source['length'])

    def enter(self, now):
        p = self.planned
        self.current, self.origin = p['target'], now
        self.entries.append((now,self.current,p['request']))
        self.event(now,'enter',p['request'],section=self.current)
        self.planned = None
        if self.deferred:
            command, self.deferred = self.deferred, None
            self.event(now,'resume',command[1],target=command[2])
            self.propose(now,command)

    def run(self, requests, end):
        queue = deque(requests)
        while queue or self.planned:
            p = self.planned
            tick = min(queue[0][0] if queue else end,
                       p['enter' if p['phase']=='locked' else 'start'] if p else end)
            if tick >= end:
                break
            if p and p['phase']=='locked' and p['enter']==tick:
                self.enter(tick)
            while queue and queue[0][0]==tick:
                command = queue.popleft()
                self.event(tick,'request',command[1],target=command[2])
                self.propose(tick,command)
            p = self.planned
            if p and p['phase']=='waiting' and p['start']==tick:
                p['phase'] = 'locked'
                self.event(tick,'lock',p['request'],target=p['target'])
                if tick < p['enter']:
                    self.pickups.append((p['enter'],p['target'],p['request']))
                else:
                    self.enter(tick)


def expand_notes(conductor, end):
    notes = []
    def add(section, request, role, cycle, origin, note, stop):
        index, local, duration, pitch, voice, level = note
        at = origin+local
        if at < stop:
            notes.append(dict(at=at,end=min(at+duration,stop),section=section,role=role,cycle=cycle,
                              note=index,local=local,request=request,pitch=pitch,voice=voice,level=level))
    entries = conductor.entries
    for i, (start, section, request) in enumerate(entries):
        stop = entries[i+1][0] if i+1<len(entries) else end
        material = conductor.sections[section]
        for cycle in range(ceil((stop-start)/material['length'])):
            origin = start+cycle*material['length']
            for note in material['notes']:
                if note[1] >= 0:
                    add(section,request,'body',cycle,origin,note,stop)
    for entry, section, request in conductor.pickups:
        for note in conductor.sections[section]['notes']:
            if note[1] < 0:
                add(section,request,'pickup',0,entry,note,end)
    return sorted(notes,key=lambda n:(n['at'],n['request'],n['note']))


def rehearse(score, trace):
    sections,routes,requests,end = validate(score,trace)
    conductor = Conductor(sections,routes,score['start'])
    conductor.run(requests,end)
    return dict(log=conductor.log,notes=expand_notes(conductor,end),pending=conductor.planned,
                deferred=conductor.deferred,end=end)


def save_json(path, content):
    path.write_text(json.dumps(content,indent=2,ensure_ascii=False,default=str)+'\n',encoding='utf-8')


def publish(score, trace, dest):
    from synth import write_wav, frame
    result = rehearse(score,trace)
    if dest.exists():
        raise ValueError(f'output exists: {dest}; choose a new directory')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='.cueweave-') as work:
        package = Path(work)/'bundle'
        package.mkdir()
        save_json(package/'score.json',score)
        save_json(package/'requests.json',trace)
        save_json(package/'decisions.json',{k:v for k,v in result.items() if k!='notes'})
        fields = ['at','end','first_frame','stop_frame','section','role','cycle','note','local','request','pitch','voice','level']
        with (package/'notes.csv').open('w',encoding='utf-8',newline='') as out:
            writer = csv.DictWriter(out,fields)
            writer.writeheader()
            for n in result['notes']:
                writer.writerow(dict(n,first_frame=frame(n['at'],score['bpm']),stop_frame=frame(n['end'],score['bpm'])))
        stats = write_wav(package/'preview.wav',result,score['bpm'])
        save_json(package/'audio.json',stats)
        package.rename(dest)
    return result, stats


def main():
    parser = argparse.ArgumentParser(description='Cueweave · rehearse a state-driven score into WAV and an exact-beat trace.')
    parser.add_argument('score',type=Path)
    parser.add_argument('requests',type=Path)
    parser.add_argument('output',type=Path,help='new output directory')
    args = parser.parse_args()
    try:
        score, trace = (json.loads(p.read_text(encoding='utf-8')) for p in (args.score,args.requests))
        result, stats = publish(score,trace,args.output)
    except (ValueError,OSError) as exc:
        parser.exit(2, f'cueweave: {exc}\n')
    for event in result['log']:
        if event['kind']=='enter':
            print(f"beat {str(event['at']):>6}  {event['section']}   R{event['request']}")
    print(f"{len(result['notes'])} notes | {stats['frames']} frames | {args.output}/preview.wav")

if __name__ == '__main__':
    main()
