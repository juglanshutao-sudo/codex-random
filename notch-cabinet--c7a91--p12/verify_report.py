"""Verify a Notch Cabinet audit with an independent inverse-coordinate sampler."""
from argparse import ArgumentParser
from functools import lru_cache
from itertools import combinations, product
import json
from pathlib import Path

def require(condition,message):
    if not condition:
        raise ValueError(message)

@lru_cache(maxsize=8192)
def sample(rows,size,turn,dx,dy):
    block=8//size
    sums=[0]*(size*size)
    for x,y in product(range(8),repeat=2):
        u,v=(x-dx)%8,(y-dy)%8
        for _ in range(turn):
            u,v=v,7-u
        sums[(y//block)*size+x//block]+=int(rows[v][u])
    return tuple(sums)

def distance(a,b):
    return sum(abs(x-y) for x,y in zip(a,b))

def verify(report):
    require(report['format']=='notch-cabinet-scale-report' and report['version']==1,'Unexpected report format')
    require(report['scales']==[8,4,2,1] and report['denominator']==64,'Unexpected scales or distance denominator')
    rotate,shift=report['rotate'],report['shift']
    require(type(rotate) is bool and type(shift) is bool,'Invalid transform settings')
    tiles={x['id']:tuple(x['rows']) for x in report['tiles']}
    require(2<=len(tiles)<=9 and len(tiles)==len(report['tiles']),'Invalid plate size or duplicate IDs')
    for rows in tiles.values():
        require(len(rows)==8 and all(len(r)==8 and set(r)<={'0','1'} for r in rows),'Invalid binary plate')
    expected=list(combinations(tiles,2))
    pairs=report['pairs']
    require([(p['left'],p['right']) for p in pairs]==expected,'Missing, reordered or duplicate pairs')
    all_units=[]
    for p in pairs:
        A,B=tiles[p['left']],tiles[p['right']]
        require(len(p['samples'])==4,'Missing sample sizes')
        recorded=[]
        for size,entry in zip(report['scales'],p['samples']):
            ax,ay=entry['a']
            turn,bx,by=entry['b']
            require(all(type(v) is int and 0<=v<8 for v in (ax,ay,bx,by)),'Invalid shift')
            require(type(turn) is int and 0<=turn<4 and (rotate or turn==0),'Invalid turn')
            require(shift or (ax,ay,bx,by)==(0,0,0,0),'Shift disallowed')
            units=distance(sample(A,size,0,ax,ay),sample(B,size,turn,bx,by))
            require(units==entry['units'],'Witness disagrees with recorded distance')
            # Both sides may move, even the anchor at full block offsets. At
            # native size, simultaneous translation preserves pixel distance.
            leftshift=range(8) if shift and size!=8 else (0,)
            steps=range(8) if shift else (0,)
            left={sample(A,size,0,x,y) for x,y in product(leftshift,repeat=2)}
            right={sample(B,size,t,x,y) for t,x,y in product(range(4) if rotate else (0,),steps,steps)}
            optimum=min(distance(a,b) for a,b in product(left,right))
            require(units==optimum,'A better allowed alignment exists')
            recorded.append(units)
        all_units.append(recorded)
    require(len(report['summary'])==4,'Missing summaries')
    for k,(size,summary) in enumerate(zip(report['scales'],report['summary'])):
        col=[s[k] for s in all_units]
        losses=[j for j,s in enumerate(all_units) if s[k]==0 and s[0]>0]
        best=max(losses,key=lambda j:all_units[j][0]) if losses else col.index(min(col))
        expected_summary=dict(size=size,minimumUnits=min(col),collisionCount=col.count(0),scaleOnlyCount=len(losses),
                              example=list(expected[best]),nativeUnits=all_units[best][0],exampleUnits=col[best])
        require(summary==expected_summary,'Summary or example disagrees with pair data')
    return {'pairs':len(pairs),'scales':4,'witnesses_replayed_and_minima_checked':len(pairs)*4,
            'collisions':[row['collisionCount'] for row in report['summary']],
            'scale_losses':[row['scaleOnlyCount'] for row in report['summary']]}

if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('file',type=Path)
    args=parser.parse_args()
    try:
        print(json.dumps(verify(json.loads(args.file.read_text())),indent=2))
    except (ValueError,KeyError,TypeError,IndexError,OSError) as error:
        parser.exit(1,'Invalid audit: '+str(error)+'\n')
