"""Independently check a conditional proof downloaded by the branch viewer."""
import argparse
import json
from pathlib import Path
from verify import actions, flip, optimal, proofs, verify

def verify_branch(record):
    assert record['format'] == 'chamber-arrows/branch-proof/1'
    board,side = proofs[record['id']]['board'],'W'
    for step in record['prefix']:
        board=actions(board,side)[tuple(step)]
        side=flip(side)
    assert (board,side) == (record['board'],record['side'])
    child=actions(board,side)[tuple(record['move'])]
    proof=record['continuation']
    assert (child,flip(side)) == (proof['board'],proof['side'])
    size=verify(proof)
    w,d=optimal(child,flip(side))
    assert (not w,d+1) == (record['win'],record['plies'])
    return size

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('certificate',type=Path)
    args=parser.parse_args()
    r=json.loads(args.certificate.read_text())
    count=verify_branch(r)
    print(r['id'],'prefix',len(r['prefix']),'fixed choice',r['move'],'win',r['win'],'plies',r['plies'],'continuation nodes',count)
