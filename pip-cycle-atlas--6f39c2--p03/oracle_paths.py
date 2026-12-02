from itertools import combinations_with_replacement as dice, product
from collections import Counter
import json
def run(sides, cap, total):
    all_dice = [d for d in dice(range(1,cap+1),sides) if sum(d) == total]
    edge = {}
    for a,b in product(all_dice, repeat=2):
        wins = sum(x>y for x in a for y in b)
        loss = sum(x<y for x in a for y in b)
        edge[a,b] = (wins>loss) - (wins<loss)
    paths = Counter(edge[a,c] for a,b,c in product(all_dice, repeat=3) if edge[a,b]>0 and edge[b,c]>0)
    return dict(sides=sides, cap=cap,total=total, dice=len(all_dice), two_step_paths=sum(paths.values()),closed_transitively=paths[1],closed_as_cycle=paths[-1],closed_as_tie=paths[0],unique_cycles=paths[-1]//3)
print(json.dumps([run(6,6,21),run(5,5,15),run(4,5,12),run(3,5,9), run(3,9,15)],indent=2))
