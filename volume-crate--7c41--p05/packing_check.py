"""Independent subset-DP oracle for small inventories and bounded-search diagnostics."""
from itertools import combinations_with_replacement
from crate import optimize


def oracle(weights, room):
    # Lexicographic (trips, occupied in last trip). Try each possible last object.
    states = [(1,0)]
    for mask in range(1, 1 << len(weights)):
        options = []
        for i, weight in enumerate(weights):
            if mask & (1 << i):
                count, last = states[mask ^ (1 << i)]
                options.append((count, last+weight) if last+weight<=room else (count+1,weight))
        states.append(min(options))
    return states[-1][0]


def trial(sizes, room, budget):
    rows = [dict(path=str(i),size=w) for i,w in enumerate(sizes)]
    selected, info = optimize(rows,room,1,budget)
    costs = [0]*selected
    for row in rows:
        costs[row['volume']-1] += row['size']
    assert max(costs)<=room and sum(costs)==sum(sizes)
    return info


if __name__=='__main__':
    total, improved = 0,0
    for n in range(0,7):
        for sizes in combinations_with_replacement(range(0,8),n):
            best = oracle(sizes,10)
            info = trial(sizes,10,50000)
            assert info['optimal'] and best==info['result_volumes']==info['lower_bound']
            limited = trial(sizes,10,1)
            assert limited['lower_bound']<=best<=limited['result_volumes']
            assert limited['optimal']==(limited['lower_bound']==limited['result_volumes'])
            improved += (best < info['first_fit_volumes'])
            total += 1
    print(f'{total} distinct multisets, {improved} strict volume-count improvements; all matched independent subset DP.')
    for budget in (0,1,9,100):
        print('Counterexample, node cap',budget,trial([6,5,3,2,2,2],10,budget))
    print('65+ positive files:',trial([6,5,3,2,2,2]*11,10,50000))
