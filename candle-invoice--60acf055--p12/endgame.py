"""Exact advice for the last three nights, using only information revealed so far."""
import argparse
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from itertools import combinations_with_replacement
import json
from pathlib import Path

from wick import SHOPS, decode_move, moves, start, total

FAIR_PAIRS = tuple((a,b,1 if a==b else 2)
                   for a,b in combinations_with_replacement(range(1,7),2))


@dataclass(frozen=True)
class Outcome:
    coins: int
    renewals: int
    cases: int

    def rank(self, goal):
        # Every candidate at one decision node has the same denominator.
        if goal=='lease':
            return self.renewals,self.coins
        return self.coins,self.renewals


def forecast(shop, state, night, pair, goal='coins'):
    """Return exact totals per legal action. Night is zero-indexed, currently revealed."""
    if night not in (3,4,5):
        raise ValueError('仅在第 4、5、6 夜使用终局算盘')
    if goal not in ('coins','lease'):
        raise ValueError('未知目标')

    @lru_cache(None)
    def before_roll(next_night, state):
        if next_night==6:
            net=total(shop,state)[2]
            return Outcome(net,int(net>=shop['target']),1)
        coins=renewals=0
        for a,b,weight in FAIR_PAIRS:
            possible=(before_roll(next_night+1,m.state) for m in moves(shop,state,next_night,(a,b)))
            best=max(possible,key=lambda result:result.rank(goal))
            coins+=weight*best.coins
            renewals+=weight*best.renewals
        return Outcome(coins,renewals,36**(6-next_night))

    return [(m,before_roll(night+1,m.state)) for m in moves(shop,state,night,pair)]


def show(shop, state, night, pair, goal):
    reports=forecast(shop,state,night,pair,goal)
    best=max(out.rank(goal) for _,out in reports)
    print('以续租率为先，平手比净收。' if goal=='lease' else '以平均净收为先，平手比续租率。')
    print('燃骰  单号   平均净收                续租机会')
    for m,out in reports:
        expected=Fraction(out.coins,out.cases)
        win=Fraction(out.renewals,out.cases)
        star=' *' if out.rank(goal)==best else ''
        print(f'{m.step:4}  {m.order:2}     {str(expected):>8} ({float(expected):5.2f})'
              f'   {str(win):>8} ({float(win):6.1%}){star}')
    print('星号为此目标的并列最佳。只用当下状态与尚未掷出的公平骰分布。')


def revealed(record, number):
    shop=SHOPS[record['shop']]
    night=number-1
    if night not in (3,4,5):
        raise ValueError('请选择第 4、5、6 夜')
    state=start(shop)
    for previous in range(night):
        state=decode_move(shop,state,previous,record['dice'][previous],record['choices'][previous]).state
    return shop,state,night,record['dice'][night]


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('record',type=Path)
    parser.add_argument('--night',type=int,choices=(4,5,6),default=5)
    parser.add_argument('--goal',choices=('coins','lease'),default='coins')
    args=parser.parse_args()
    try:
        record=json.loads(args.record.read_text(encoding='utf8'))
        shop,state,night,pair=revealed(record,args.night)
        print(f'{shop["title"]}　夜 {args.night}　骰 {pair}　燃线 {state.wick}　结存 {state.wax}')
        show(shop,state,night,pair,args.goal)
    except (ValueError,KeyError,IndexError,TypeError,OSError) as exc:
        parser.exit(1,f'无法分析本夜：{exc}\n')
