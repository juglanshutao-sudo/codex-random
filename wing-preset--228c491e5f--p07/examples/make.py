"""Rebuild the three fictional prompt books in this directory."""
from copy import deepcopy
import json
from pathlib import Path

root = Path(__file__).parent

def place(id, name, kind, wing='none'):
    return dict(id=id, name=name, kind=kind, wing=wing)

def move(id,cue,prop,source,target,operator):
    return dict(id=id,cue=cue,prop=prop,step=1,operator=operator,**{'from':source,'to':target})

def save(plan):
    (root/(plan['revision']+'.json')).write_text(json.dumps(plan, indent=2)+'\n',encoding='utf-8')

base = dict(production='glass-cottage', title='The Glass Cottage', revision='dress-1',
            places=[place('SL','Prompt table', 'station','left'),place('SR','Arch table','station','right'),
                    place('Ana','Ana Vale','person'),place('Bo','Bo Ellis','person'),
                    place('Kit','Kit Bell','person','left'),place('Sol','Sol Reed','person','right')],
            props=[dict(id='K1', name='Brass key',preset='SL',home='SL',preset_by='Kit',reset_by='Kit'),
                   dict(id='K2', name='Brass key',preset='SR',home='SR',preset_by='Sol',reset_by='Sol')],
            cues=[dict(id='Q'+str(i),order=i*10,name=n,scene=s) for i,(n,s) in enumerate([
                ('Door opens','I · Vestibule'),('Letter falls','I · Vestibule'),
                ('Second bell','II · Gallery'),('Lantern out','II · Gallery')],1)],
            moves=[move('get-1','Q1','K1','SL','Ana','Kit'),move('drop-1','Q2','K1','Ana','SR','Ana'),
                   move('get-2','Q3','K2','SR','Bo','Sol'),move('again-1','Q4','K1','SR','Ana','Ana')])
save(base)
changed=deepcopy(base)
changed.update(revision='dress-2')
changed['moves'][1]['to']='SL'
save(changed)
fixed=deepcopy(changed)
fixed.update(revision='dress-3')
fixed['cues'].append(dict(id='Q3a',order=35,name='Runner crosses',scene='II · Gallery'))
fixed['moves'].append(move('cross-1','Q3a','K1','SL','SR','Kit'))
save(fixed)
