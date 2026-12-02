"""Enumerate every chronological play and compare its distinct trees to interval DP."""
import json
from game import paths, evaluate
from oracle import count_trees
from roster import BILLS

def analyze(b):
    rows = {p:p for p in b.order}
    total = wins = 0
    trees = set()
    witness = None
    firsts = set()
    for solo, path in paths([(p, False) for p in b.order]):
        total+=1
        if solo!=b.solo or b.duet and b.duet not in path and b.duet[::-1] not in path:
            continue
        wins+=1
        witness=witness or path
        firsts.add(path[0])
        branches=rows.copy()
        for event in evaluate(b.order,b.solo,b.duet,path)['events']:
            a,c=event['pair']
            branches[event['winner']]=f'({branches[a]}{branches[c]})'
        trees.add(branches[solo])
    oracle_wins,total_trees=count_trees(b.order,b.solo,b.duet)
    assert len(trees)==oracle_wins and wins>0
    return dict(schedules=total,winning_schedules=wins,trees=total_trees,winning_trees=oracle_wins,
                viable_openings=sorted(firsts),example=list(witness),
                fixed_voice_winning_trees=count_trees(b.order,b.solo,b.duet,False)[0])

if __name__=='__main__':
    print(json.dumps({bid:analyze(bill) for bid,bill in BILLS.items()},ensure_ascii=False,indent=2))
