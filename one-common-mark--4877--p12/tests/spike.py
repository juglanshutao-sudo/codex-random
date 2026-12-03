"""Independent, exhaustive integer-mask experiment on unpermuted lines."""
from itertools import combinations
import json

def plane(q):
    affine = [{x*q+(m*x+b)%q for x in range(q)} | {q*q+m}
              for m in range(q) for b in range(q)]
    vertical = [{x*q+y for y in range(q)} | {q*q+q} for x in range(q)]
    return [sum(1 << k for k in s) for s in affine + vertical + [set(range(q*q,q*q+q+1))]]

def edits(deck, alphabet):
    for i, card in enumerate(deck):
        for old in range(alphabet):
            if not card >> old & 1:
                continue
            for new in range(alphabet):
                if not card >> new & 1:
                    yield i, old, new, card ^ (1 << old) ^ (1 << new)

def conflicts(deck):
    return [(a,b) for a,b in combinations(range(len(deck)),2) if (deck[a]&deck[b]).bit_count()!=1]

def recover(deck, alphabet):
    broken = conflicts(deck)
    return [(i,old,new) for i,old,new,line in edits(deck,alphabet)
            if all(i in p for p in broken)
            and all((line&other).bit_count()==1 for j,other in enumerate(deck) if i!=j)]

if __name__ == '__main__':
    results=[]
    for q in (2,3):
        cards=plane(q)
        assert not conflicts(cards)
        count=0
        for i,missing,extra,line in edits(cards,len(cards)):
            damaged=cards[:]
            damaged[i]=line
            assert recover(damaged,len(cards))==[(i,extra,missing)]
            count+=1
        results.append(dict(order=q,cards=len(cards),pairs=len(list(combinations(cards,2))),all_corruptions=count,unique=count))
    ambiguous=recover([0b0011,0b1100],4)
    assert len(ambiguous)==8
    print(json.dumps(dict(complete=results, two_disjoint_two_mark_cards=dict(alphabet=4,repairs=ambiguous)),indent=2))
