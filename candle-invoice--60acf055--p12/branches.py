"""For a logged position, group full-knowledge final scores by this night's wick die."""
from functools import lru_cache
import json
from wick import BASE, SHOPS, moves, start, total, decode_move

for key, shop in SHOPS.items():
    record=json.loads((BASE/'examples'/f'{key}-play.json').read_text())
    dice=record['dice']
    @lru_cache(None)
    def future(night, state):
        if night==6:return total(shop,state)[2]
        return max(future(night+1,m.state) for m in moves(shop,state,night,dice[night]))
    state=start(shop)
    for i,pair in enumerate(dice):
        print(key,'night',i+1,'start',state,'pair',pair,'full-knowledge net by wick',end=' ')
        for step in sorted(set(pair)):
            print(step,'=>',max(future(i+1,m.state) for m in moves(shop,state,i,pair) if m.step==step),end='; ')
        print()
        state=decode_move(shop,state,i,pair,record['choices'][i]).state
