"""Interval-partition reference. Never imports the gameplay resolver."""
from collections import Counter
from functools import lru_cache
from roster import CAST

def count_trees(order, solo, duet, encore=True):
    left_wins = {'BB','DD','RR','BD','DR','RB'}
    target = set(duet or '')
    @lru_cache(None)
    def interval(lo, hi):
        if hi == lo + 1:
            return {(order[lo], False): 1}
        results = Counter()
        for mid in range(lo + 1, hi):
            for (a, seen_a), count_a in interval(lo, mid).items():
                for (b, seen_b), count_b in interval(mid, hi).items():
                    va = CAST[a].encore if encore and mid-lo > 1 else CAST[a].opening
                    vb = CAST[b].encore if encore and hi-mid > 1 else CAST[b].opening
                    winner = a if va + vb in left_wins else b
                    seen = seen_a or seen_b or {a, b} == target
                    results[winner, seen] += count_a * count_b
        return results
    final = interval(0, len(order))
    good = sum(n for (w,seen),n in final.items() if w == solo and (not duet or seen))
    return good, sum(final.values())

if __name__ == '__main__':
    for encore in (True, False):
        for order, solo, duet in [('ABCDE','A',None), ('ABCDEFGH','C','FH')]:
            print(order, solo, duet, 'encore=', encore, 'trees=', count_trees(order,solo,duet,encore))
