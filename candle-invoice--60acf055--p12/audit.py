"""Run paired, seeded games to compare unknown-roll policies with a known-roll ceiling."""
import argparse
import csv
import random
import statistics
import sys

from wick import SHOPS, ceiling, moves, start, total


def play_policy(shop, dice, policy):
    orders = {row[0]: row for row in shop['orders']}
    state = start(shop)
    for night, pair in enumerate(dice):
        options = list(moves(shop, state, night, pair))
        if policy in ('small', 'large'):
            want = (min if policy == 'small' else max)(pair)
            options = [m for m in options if m.step == want]
        # All three use the same order choice: highest current receipt, then
        # keep the greater wax balance, then take the faster landing.
        def rank(move):
            value = orders[move.order][5] if move.order != '-' else 0
            return (value, move.state.wax, move.step)
        state = max(options,key=rank).state
    return total(shop,state)[2]


def panel(size):
    for seed in range(size):
        rng=random.Random(seed)
        dice=[(rng.randint(1,6),rng.randint(1,6)) for _ in range(6)]
        for name,shop in SHOPS.items():
            scores=[play_policy(shop,dice,k) for k in ('small','large','receipt')]
            bound=ceiling(shop,dice)
            assert max(scores)<=bound
            yield (seed,name,' '.join(f'{a}{b}' for a,b in dice),*scores,bound)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seeds',type=int,default=192)
    parser.add_argument('--csv',action='store_true')
    args=parser.parse_args()
    if args.seeds < 1:parser.error('at least one seed is required')
    rows=list(panel(args.seeds))
    if args.csv:
        writer=csv.writer(sys.stdout,lineterminator='\n')
        writer.writerow(('seed','shop','pairs','small','large','receipt','full_knowledge'))
        writer.writerows(rows)
        return
    print('shop policy count min q1 median q3 max mean lease_hits')
    for name,shop in SHOPS.items():
        for col,policy in enumerate(('small','large','receipt','full_knowledge'),3):
            scores=sorted(r[col] for r in rows if r[1]==name)
            quartiles=[scores[int((len(scores)-1)*q)] for q in (.25,.75)]
            print(name,policy,len(scores),scores[0],quartiles[0],statistics.median(scores),
                  quartiles[1],scores[-1],round(statistics.mean(scores),2),sum(s>=shop['target'] for s in scores))

if __name__=='__main__':main()
