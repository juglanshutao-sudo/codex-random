"""Check every new root candidate plus legal replies below both sides of the study boards."""
import copy
import json
from subprocess import check_output
from verify import ROOT
from verify_branch import verify_branch

script = """
import {tables} from './tables.mjs';
import {moves,apply,other} from './engine.mjs';
import {branchCertificate} from './study.mjs';
const result=[];
for(const [id,t] of Object.entries(tables).filter(([,v])=>v.study)){
  function visit(board,side,prefix){
    for(const move of moves(board,side)){
      result.push(branchCertificate(id,prefix,board,side,move));
      if(prefix.length===0) visit(apply(board,move),other(side),[move]);
    }
  }
  visit(t.board,'W',[]);
}
console.log(JSON.stringify(result));
"""
records=json.loads(check_output(['node','--input-type=module','-e',script],cwd=ROOT,text=True))
for r in records:
    verify_branch(r)
root=sum(not r['prefix'] for r in records)
print(f'{root} root choices, {len(records)-root} black replies. Fixed-choice outcome, distance, legal prefix, proof coverage and optimal replay checked independently.')
target=next(r for r in records if r['id']=='keyhole' and r['move']==[6,5,0] and not r['prefix'])
for field,value in [('move',[0,4,9]),('win',True),('plies',10),('prefix',[[6,3,6]])]:
    altered=copy.deepcopy(target)
    altered[field]=value
    try:
        verify_branch(altered)
    except (AssertionError,KeyError):
        continue
    raise AssertionError('failed to reject altered '+field)
print('Rejected altered move, outcome, distance and replay prefix.')
