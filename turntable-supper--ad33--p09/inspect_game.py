"""Repeatable play study: fixed seeds, a myopic policy, and the fourth-turn fork."""
import argparse
import csv
import json
import random
from pathlib import Path
from table import ROOT, decode_moves, menu_path, read_recipe, record
from src.supper import DIRECTIONS, load_choices, meals, replay, solve, start, step, won


def simulate(recipe, policy, rng=None):
    state=start(recipe)
    moves=[]
    while state.turn < 9:
        if policy=='random':
            move=(rng.choice(load_choices(state)),rng.choice(DIRECTIONS))
        else:
            best=None
            for choice in load_choices(state):
                for rotation in DIRECTIONS:
                    after,_=step(recipe,state,choice,rotation)
                    score=(after.wishes_met.bit_count(),sum(min(n,2) for n in after.counts),sum(after.counts))
                    if best is None or score>best:
                        best=score
                        move=(choice,rotation)
        moves.append(move)
        state,_=step(recipe,state,*move)
    return state,moves


def main(out,n=2000):
    out.mkdir(parents=True,exist_ok=True)
    report={'uniform_trials_per_menu':n,'seeds':f'0..{n-1}','menus':{}}
    with (out/'policy-trials.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f)
        w.writerow(('menu','seed','moves_choice:signed_rotation','portions_by_seat','wishes_met','all_six'))
        for key in ('river','ferry'):
            recipe=read_recipe(menu_path(key))
            wins=0
            for seed in range(n):
                state,moves=simulate(recipe,'random',random.Random(seed))
                wins+=won(state)
                w.writerow((key,seed,' '.join(f'{c}:{r}' for c,r in moves),' '.join(map(str,state.counts)),state.wishes_met.bit_count(),int(won(state))))
            state,moves=simulate(recipe,'greedy')
            _,events=replay(recipe,moves)
            record(out/f'{key}-greedy.json',recipe,moves)
            report['menus'][key]={'uniform_wins':wins,'greedy_win':won(state),'greedy_bowls':meals(events)}
    recipe=read_recipe(menu_path('ferry'))
    good=decode_moves(ROOT/'replays/ferry-win.json',recipe)
    bad=decode_moves(ROOT/'replays/ferry-missed-beans.json',recipe)
    good_final,ge=replay(recipe,good)
    bad_final,be=replay(recipe,bad)
    keep,good_stats=solve(recipe,replay(recipe,good[:4])[0])
    lose,bad_stats=solve(recipe,replay(recipe,bad[:4])[0])
    assert keep is not None and lose is None
    report['ferry_fork']={'win_before_fifth':True,'win_if_changed_fourth':False,'search_from_kept':good_stats,
                        'search_from_changed':bad_stats,'winning_bowls':meals(ge),'changed_bowls':meals(be),
                        'identical_counts':good_final.counts==bad_final.counts,'differing_moves':[i+1 for i,(x,y) in enumerate(zip(good,bad)) if x!=y]}
    (out/'study.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='重做两桌的固定种子与近视策略实验')
    parser.add_argument('directory',type=Path)
    args=parser.parse_args()
    main(args.directory)
