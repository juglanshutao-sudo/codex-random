"""Independent finite-horizon enumeration of each option in the strategy display."""
import json
import subprocess
from collections import Counter
from functools import lru_cache
from itertools import product
from pathlib import Path

root=Path(__file__).resolve().parents[1]
track={'L':'PC','P':'LT','T':'PC','C':'LTR','R':'C'}
# Encoding, stage caller times and goal positions are transcribed from the printed worksheets.
plots={
 'half-turn':(('P',0,'R',0),('C',1,'R',0),3,(),{}),
 'crossing':(('L',0,'R',0),('R',0,'L',0),4,(),{}),
 'lights-up':(('L',0,'R',0),('C',1,'R',1),6,(1,),{3:'L'})}

def moves(state,group,quiet):
    site,side=state[2*group:2*group+2]
    yield 'hold',(site,side)
    if group or not quiet:
        for n in track[site]:yield n,(n,side)
    if site=='T' and not quiet:yield 'flip',(site,1-side)

def children(plot,state,beat):
    _,_,_,silence,actors=plots[plot]
    for (a,ac),(b,bc) in product(moves(state,0,beat in silence),moves(state,1,beat in silence)):
        if ac[0]==bc[0] or (ac[0],bc[0])==(state[2],state[0]):continue
        if actors.get(beat) in (state[0],state[2],ac[0],bc[0]):continue
        yield (a,b),ac+bc

@lru_cache(maxsize=None)
def count_at(plot,state,completed,end):
    if completed==end:return int(state==plots[plot][1])
    return sum(count_at(plot,n,completed+1,end) for _,n in children(plot,state,completed+1))

def check_score(plot,score):
    state=plots[plot][0]
    for b,cue in enumerate(score,1):
        state=dict(children(plot,state,b))[tuple(cue)]
    assert state==plots[plot][1] and len(score)<=plots[plot][2]

def main():
    emitted=subprocess.check_output(['node','tests/strategy_dump.js'],cwd=root,text=True)
    counts=Counter();checkpoints=set()
    raw=[]
    for line in emitted.splitlines():
        item=json.loads(line)
        plot,beat,pair,detail=item['plot'],item['beat'],item['pair'],item['detail']
        counts[pair['outcome']]+=1;checkpoints.add((plot,beat))
        state=tuple(item['before']);cue=tuple(pair['cue']);limit=plots[plot][2]
        after=dict(children(plot,state,beat)).get(cue)
        if after is None:
            assert pair['outcome']=='conflict'
            truth='conflict'
        else:
            assert tuple(pair['after'])==after
            first=next((b for b in range(beat,limit+9) if count_at(plot,after,beat,b)),None)
            if first is not None and first<=limit:
                ways=count_at(plot,after,beat,first)
                assert (pair['outcome'],pair['earliest'],pair['ways'])==('on-time',first,ways)
                check_score(plot,detail['readyScore'])
            else:
                assert pair['outcome']=='late' and detail.get('lateEarliest')==first
            truth={'earliest_if_extended':first,'ways_at_first':count_at(plot,after,beat,first) if first else 0}
        raw.append({'plot':plot,'beat':beat,'before':state,'cue':cue,'classification':pair['outcome'],'independent':truth})
    assert len(checkpoints)==13
    for f in ['lights-up.json','lights-up-alternate.json']:
        check_score('lights-up',json.loads((root/'demo'/f).read_text()))
    (root/'evidence'/'v3'/'strategy-cases.jsonl').write_text('\n'.join(json.dumps(r) for r in raw)+'\n')
    print('Independent Python transition model vs actual JS result.',len(checkpoints),'checkpoints,',len(raw),'action pairs.',dict(counts))
    print('Both exported six-beat scores independently replayed; all on-time synthesized scores reached their target by the deadline.')
if __name__=='__main__':main()
