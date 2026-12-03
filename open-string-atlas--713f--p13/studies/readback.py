"""Independent consumer. Imports no production modules."""
from array import array
import argparse
import json
import math
from pathlib import Path
import re
import sys
import wave
import xml.etree.ElementTree as ET


def midi(token):
    letter, acc, octave=re.fullmatch('([A-G])([#b♯♭]?)([0-9])', token).groups()
    return 12*(int(octave)+1)+'C D EF G A B'.index(letter)+{'':0,'#':1,'♯':1,'b':-1,'♭':-1}[acc]


def read_xml(path):
    part=ET.parse(path).find('part')
    events=[]
    for measure in part.findall('measure'):
        for note in measure.findall('note'):
            length = int(note.findtext('duration'))/4
            if note.find('chord') is None:
                events.append((length,[]))
            assert length==events[-1][0]
            if note.find('rest') is not None:
                continue
            p=note.find('pitch')
            val=midi(p.findtext('step')+p.findtext('octave'))+int(p.findtext('alter','0'))
            n=note.find('notations/technical')
            events[-1][1].append((val,int(n.findtext('string')),int(n.findtext('fingering'))))
    return events


def check(source, directory):
    raw=json.loads(source.read_text())
    report=json.loads((directory/'routes.json').read_text())
    expected=[(e['beats'],[midi(n) for n in e['notes']]) for e in raw['events']]
    standard=list(map(midi,raw['standard']))
    for i,(setup,route) in enumerate(zip(raw['tunings'],report['tunings']),1):
        if not route['possible']:
            assert route['errors']
            continue
        tuned=list(map(midi,setup['strings']))
        stem=f'tuning-{i}'
        sound=read_xml(directory/(stem+'-sound.musicxml'))
        written=read_xml(directory/(stem+'-written.musicxml'))
        assert len(written)==len(sound)==len(expected)==len(route['path'])
        for (beats,notes),(beats2,s),(beats3,w),event in zip(expected,sound,written,route['path']):
            assert beats==beats2==beats3==event['beats'] and len(w)==len(s)==len(notes)==len(event['notes'])
            assert len({x[1] for x in s})==len(s)
            for target, (concert,string,finger),(spelled,string2,finger2),item in zip(notes,s,w,event['notes']):
                assert string==string2==item['string'] and finger==finger2==item['finger']
                assert concert==target==item['sound']==spelled+tuned[4-string]-standard[4-string]
                assert item['stop']==spelled-standard[4-string] and spelled==item['written']
        with wave.open(str(directory/(stem+'.wav'))) as w:
            assert w.getnchannels()==1 and w.getsampwidth()==2
            rate=w.getframerate()
            data=array('h',w.readframes(w.getnframes()))
        if sys.byteorder=='big':
            data.byteswap()
        assert len(data)==round(sum(b for b,_ in expected)*60/raw['tempo']*rate)
        assert max(map(abs,data),default=0)<32767
        start=0
        for ev,(beats,notes) in enumerate(expected,1):
            end=start+beats*60/raw['tempo']
            if not notes:
                assert not any(data[round(start*rate):round(end*rate)])
            else:
                # Integrate a steady interior window against each independently
                # reconstructed fundamental and its nearest semitone neighbours.
                offset=round((start+(end-start)*.35)*rate)
                length=round(min(.18,(end-start)*.4)*rate)
                segment=data[offset:offset+length]
                def power(value):
                    omega=2*math.pi*440*2**((value-69)/12)/rate
                    re=sum(s*math.cos(omega*j) for j,s in enumerate(segment))
                    im=sum(s*math.sin(omega*j) for j,s in enumerate(segment))
                    return (re*re+im*im)/max(1,length)**2
                for target in set(notes):
                    assert power(target)>1e4, (i,ev,target)
                    for near in (target-1,target+1):
                        if near not in notes:
                            assert power(target)>power(near), (i,ev,target,near)
            start=end
        print(f'{setup["name"]}: {len(expected)} events, {sum(len(x) for _,x in expected)} physical note identities, two XML parts, {len(data)} PCM samples, fundamental checks PASS')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('score',type=Path)
    parser.add_argument('folder',type=Path)
    args=parser.parse_args()
    check(args.score,args.folder)
