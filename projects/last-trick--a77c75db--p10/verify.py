"""Independently check a portable last-trick/1 replay with whole-trick search."""
import argparse
import json
from pathlib import Path
from tests.oracle import RANKS, SUITS, next_trick, scores

SEATS = 'NESW'

def require(condition, message):
    if not condition:
        raise ValueError(message)

def verify(path):
    raw = json.loads(path.read_text())
    require(isinstance(raw, dict) and raw.get('format') == 'last-trick/1', 'unknown format')
    board, actions = raw.get('board'), raw.get('actions')
    require(isinstance(board, dict), 'missing board')
    hands, trump = board.get('hands'), board.get('trump')
    leader, target = board.get('leader'), board.get('target')
    require(type(leader) is int and leader in range(4), 'invalid opening seat')
    require(type(target) is int and target in range(4), 'invalid target')
    require(isinstance(trump,str) and len(trump)==1 and trump in 'NSHDC', 'invalid trump')
    require(isinstance(hands,list) and len(hands)==4 and
            all(isinstance(h,list) and len(h)==3 for h in hands), 'need four three-card hands')
    cards = [card for hand in hands for card in hand]
    require(all(isinstance(c,str) and len(c)==2 and c[0] in SUITS and c[1] in RANKS for c in cards)
            and len(set(cards))==12, 'invalid or duplicate cards')
    require(isinstance(actions,list) and len(actions)<=12, 'bad action count')
    choices = scores(hands, leader, trump)
    optimum = (min if leader % 2 else max)(choices.values())
    require(target<=optimum, 'unreachable target')
    print(f'{path.name} | {trump} | target {target} | NS can force {optimum}')
    prefix, won, first_loss = (), 0, None
    for i, action in enumerate(actions):
        seat = (leader+len(prefix))%4
        require(isinstance(action,dict) and type(action.get('seat')) is int and
                action['seat']==seat, f'wrong seat on play {i+1}')
        card = action.get('card')
        options = scores(hands,leader,trump,prefix)
        require(isinstance(card,str) and card in options, f'illegal card on play {i+1}')
        if seat%2==0 and first_loss is None and options[card]<max(options.values()):
            first_loss = f'play {i+1} {SEATS[seat]} {card}: {won+max(options.values())} -> {won+options[card]}'
        prefix += (card,)
        if len(prefix)==4:
            rest, winner = next_trick(hands,leader,trump,prefix)
            won += int(winner%2==0)
            sequence=' '.join(f'{SEATS[(leader+j)%4]} {c}' for j,c in enumerate(prefix))
            print(f'  {(i+1)//4}. {sequence} | winner {SEATS[winner]} | NS {won}')
            hands,leader,prefix = rest,winner,()
    status = ('made' if won>=target else 'down') if len(actions)==12 else 'in progress'
    print(f'  {status}, {won}/{target}. First lost opportunity: {first_loss or "none"}')
    return won, status

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files',type=Path,nargs='+')
    args=parser.parse_args()
    try:
        for path in args.files:
            verify(path)
    except (OSError, ValueError) as error:
        parser.exit(1,f'invalid replay: {error}\n')
