"""Independent certificate checker. Python stdlib. No game engine dependency."""
import json
import sys
from itertools import groupby
from pathlib import Path

CELLS = {f"{'ABCDE'[r]}{q+1}": (q, r) for q in range(5) for r in range(5)
         if 2 <= q + r <= 6}
LANES = []
for axis in [lambda q,r:q, lambda q,r:r, lambda q,r:q+r]:
    for k in sorted({axis(*p) for p in CELLS.values()}):
        LANE = [c for c,p in sorted(CELLS.items(), key=lambda t:t[1]) if axis(*p)==k]
        LANES.append(LANE)


def require(value, message):
    if not value:
        raise ValueError(message)


def outcome(board, player):
    lengths = [len(list(run)) for lane in LANES
               for color, run in groupby(board.get(c) for c in lane) if color==player]
    length = max(lengths, default=0)
    if length >= 4:
        return 'four', 1
    if length == 3:
        return 'three', -1
    if len(board) == 19:
        return 'draw', 0
    return None


def verify_nodes(board, player, nodes, stats):
    legal = CELLS.keys() - board.keys()
    require(len(legal)==len(nodes) and legal=={n['move'] for n in nodes}, 'branch coverage')
    values=[]
    for node in nodes:
        c=node['move']
        next_board={**board,c:player}
        result=outcome(next_board,player)
        stats['edges']+=1
        if result:
            reason,score=result
            require(node.get('reason')==reason and 'replies' not in node, 'terminal mismatch')
            stats[reason]+=1
            distance=1
        else:
            require('reason' not in node, 'early termination')
            value,d=verify_nodes(next_board,3-player,node['replies'],stats)
            score,distance=-value,d+1
        require((score,distance)==(node['score'],node['plies']), 'score/distance '+c)
        values.append((score,distance))
    return max(values,key=lambda pair:(pair[0],pair[1] if pair[0]<0 else -pair[1]))


def check(path):
    proof=json.loads(Path(path).read_text())
    require(proof['format']=='third-or-fourth/proof-1','format')
    board={}
    player=1
    for c in proof['base']:
        require(c in CELLS and c not in board,'bad starting record')
        board[c]=player
        require(not outcome(board,player),'terminal starting record')
        player=3-player
    require(1<=19-len(board)<=7,'proof size')
    stats=dict(edges=0,three=0,four=0,draw=0)
    result=verify_nodes(board,player,proof['branches'],stats)
    print(Path(path).name,result,stats)


if __name__=='__main__':
    for filename in sys.argv[1:] or sorted((Path(__file__).resolve().parents[1]/'examples').glob('*.json')):
        check(filename)
