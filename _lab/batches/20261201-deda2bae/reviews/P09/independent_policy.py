"""Use sorted tuples of occupied positions, with no project move-generation code."""
from functools import cache
from itertools import combinations_with_replacement,product
from pathlib import Path
import json,math,subprocess,sys
@cache
def outcomes(tokens,dice):
    if not tokens or not dice: return {((),tokens)}
    result=set()
    for die in set(dice):
        rem=list(dice);rem.remove(die)
        for point in set(tokens):
            if die>point and point!=max(tokens): continue
            board=list(tokens);board.remove(point)
            if point>die: board.append(point-die)
            for used,end in outcomes(tuple(sorted(board)),tuple(rem)):
                result.add(((die,)+used,end))
    length=max(len(used) for used,end in result)
    valid={(used,end) for used,end in result if len(used)==length}
    if length==1 and len(dice)==2:
        high=max(used[0] for used,end in valid)
        valid={(used,end) for used,end in valid if used[0]==high}
    return valid
rolls=list(product(range(1,7),repeat=2))
def dice(a,b): return (a,b) if a!=b else (a,)*4
@cache
def value(tokens):
    if not tokens:return 0.
    return 1+sum(min(value(end) for _,end in outcomes(tokens,dice(a,b))) for a,b in rolls)/36
src=Path(sys.argv[1]).resolve()
module=(src/'strategy.mjs').as_uri()
code=f"""import {{strategy}} from {json.dumps(module)};
let raw='';for await(const s of process.stdin)raw+=s;
console.log(JSON.stringify(JSON.parse(raw).map(([b,d])=>strategy(b,d))))"""
cases=[(tokens,a,b) for n in [1,2,3] for tokens in combinations_with_replacement(range(1,7),n) for a,b in rolls]
payload=[([tokens.count(i) for i in range(1,7)],dice(a,b)) for tokens,a,b in cases]
paths=json.loads(subprocess.check_output(['node','--input-type=module','-e',code],input=json.dumps(payload),text=True))
worst=0
for (tokens,a,b),path in zip(cases,paths,strict=True):
    moves=tuple(m['die'] for m in path)
    board=list(tokens)
    for m in path:
        board.remove(m['from'])
        if m['to']:board.append(m['to'])
    end=tuple(sorted(board))
    allowed=outcomes(tokens,dice(a,b)); assert (moves,end) in allowed
    worst=max(worst,value(end)-min(value(z) for _,z in allowed))
assert worst<1e-10
print(len(cases),'policy choices; largest expected-roll excess',worst)
