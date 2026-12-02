"""Rebuild campaign files into an explicitly supplied output directory."""
import argparse
import json
from pathlib import Path
from edition import print_edition
from spore import generate


MISSIONS = [
    ('First flush', 1, 1), ('A fork in peat', 3, 1),
    ('Along the seam', 4, 2), ('The narrow bed', 2, 2),
    ('A debtor in loam', 1, 2), ('Last fruiting', 0, 3)
]


def build(directory):
    directory.mkdir(parents=True,exist_ok=True)
    boards=[]
    key=['# Spore Toll · solution book','',
         'Spoilers for the six field sheets. Each line is one shortest route. Other wins may exist.','']
    for number,(name,seed,tier) in enumerate(MISSIONS,1):
        board=generate(seed,tier)
        board.data['title']=name
        boards.append(board)
        (directory/f'{number:02}.json').write_text(json.dumps(board.data,indent=2)+'\n')
        turns=board.replay(board.solve())['turns']
        key.extend([f'## {number}. {name}','',f'Seed {seed}, tier {tier}. Starting enzyme {board.start.enzyme}.','',
                    '|Turn|Circle|Cross out|Enzyme left|','|---:|---|---|---:|'])
        for i,t in enumerate(turns,1):
            reply=t['rival'] or ('Win' if i==len(turns) else 'Pass')
            key.append(f"|{i}|{t['move']}|{reply}|{t['enzyme']}|")
        losing=[c for c,ok in board.opening_report().items() if not ok]
        key.extend(['','Losing openings: '+(', '.join(losing) if losing else 'none')+'.',''])
    print_edition(boards,directory/'field-sheets.pdf')
    (directory/'solutions.md').write_text('\n'.join(key)+'\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output',type=Path)
    build(ap.parse_args().output)
