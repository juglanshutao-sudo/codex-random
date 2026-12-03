import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import arrange

root=Path(__file__).resolve().parents[1]
raw=json.loads((root/'examples/crosswind.json').read_text())
raw['events']=[{'notes':['A4','A4'],'strings':[2,3],'beats':1}]
r=arrange(raw)['tunings'][1]
assert [n['written'] for n in r['path'][0]['notes']]==[69,67]
assert [n['string'] for n in r['path'][0]['notes']]==[2,3]
print('Pinned unison A4/A4 on II / III → written A4 / G4, same concert notes')
raw['events'][0]['strings']=[2,2]
e=arrange(raw)['tunings'][1]['errors'][0]
assert '同一根弦' in e['reason'] and '解除此事件指定弦' in e['adjustments']
print('Locked II / II:',e)
low=json.loads((root/'examples/low-water.json').read_text())
result=arrange(low)['tunings'][1]
assert result['playable_alternatives']==['常规定弦']
assert result['errors'][0]['adjustments']==[]
e=result['errors'][1]
assert e['adjustments']==['将 IV 弦空弦由 A3 改为 G3']
low['tunings'][1]['strings'][0]='G3'
remaining=arrange(low)['tunings'][1]['errors']
assert [e['event'] for e in remaining]==[1]
print('Low-water: changing IV alone restores event 3 and leaves event 1 blocked; standard tuning verified over whole phrase')
raw['events']=[{'notes':['C#6'],'beats':1}]
raw['max_stop']=5
r=arrange(raw)['tunings'][0]['errors'][0]
assert '把最高按音提高到 +9 半音' in r['adjustments']
print('Verified first feasible stop extension:',r['adjustments'])
raw['events']=[{'notes':['A4'],'strings':[5],'beats':1}]
try:
    arrange(raw)
    raise AssertionError('out-of-range pin accepted')
except ValueError as err:
    print('Invalid pin rejected:',err)
