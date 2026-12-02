"""Independent five-seat enumeration used to discover/verify authored contracts."""
import itertools, json, sys
from collections import defaultdict

# All entries use seat order clockwise. Per-juror tuple is taste by genre.
TASTE = ((1,-1,0),(-1,1,0),(0,-1,1),(1,0,-1),(-1,0,1))
DIRECTION = (1,-1,1,-1,1)
ALLIES = ({1,4},{2,3},{0,3},{0,4},{1,2})
PROGRAMS = [((0,1,2),(0,1,2,3,4)),((2,0,1),(2,4,3,1,0)),((1,2,0),(3,0,4,2,1))]
def resolve(seats,previous,theme):
    votes=[0]*5
    for i,j in enumerate(seats):
        n=seats[(i+DIRECTION[j])%5]
        score=TASTE[j][theme]+(2 if n in ALLIES[j] else -1)+previous[j]
        votes[j]=1 if score>0 else -1
    return tuple(votes)
def survey():
    report=[]
    for level,(themes,initial) in enumerate(PROGRAMS,1):
        costs=defaultdict(list)
        memory={}
        proof=None
        for moves in itertools.product(range(-1,5), repeat=3):
            seats=list(initial)
            previous=(0,)*5
            outcomes=''
            for stage,(theme,m) in enumerate(zip(themes,moves)):
                if m>=0:
                    n=(m+1)%5
                    seats[m],seats[n]=seats[n],seats[m]
                votes=resolve(seats,previous,theme)
                key=stage,tuple(seats)
                if key in memory and memory[key][0]!=votes and not proof:
                    proof=dict(stage=stage+1,seats=seats.copy(),a=memory[key],b=(votes,moves[:stage+1]))
                memory.setdefault(key,(votes,moves[:stage+1]))
                previous=votes
                outcomes+='Y' if votes.count(1)>=3 else 'N'
            costs[outcomes].append((sum(m>=0 for m in moves),moves))
        viable={k:dict(minimum=min(v)[0],witness=min(v)[1],paths=len(v)) for k,v in sorted(costs.items())}
        report.append(dict(level=level,enumerated=216,results=viable,memory_witness=proof))
    return report
def ballot_oracle():
    observations={}
    for level,(themes,initial) in enumerate(PROGRAMS):
        for length in (1,2,3):
            for moves in itertools.product(range(-1,5),repeat=length):
                seats=list(initial)
                prior=(0,)*5
                for theme,m in zip(themes,moves):
                    if m>=0:
                        other=(m+1)%5
                        seats[m],seats[other]=seats[other],seats[m]
                    prior=resolve(seats,prior,theme)
                key=str(level)+':'+''.join(str(m+1) for m in moves)
                observations[key]=list(prior)
    return observations
if __name__=='__main__':
    print(json.dumps(ballot_oracle() if '--ballots' in sys.argv else survey(),indent=None if '--ballots' in sys.argv else 2))
