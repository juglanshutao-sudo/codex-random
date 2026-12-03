"""Independent cell/mass/leaf ledger. Deliberately does not import the game."""


def read(log):
    a,b,n = (log[key] for key in ('a','b','side'))
    live = {}
    owners = {}
    for y in range(n):
        for x in range(n):
            if (a // 2**x) % 2 and (b // 2**y) % 2:
                leaf = f'o{x}.{y}'
                live[leaf] = [x,y]
                owners[leaf] = frozenset([leaf])
    original = set(live)
    next_id = 1
    for step in log['steps']:
        end = step['to']
        assert all(0 <= c < n for c in end)
        if 'slide' in step:
            t = step['slide']
            start = live[t]
            assert sum(start) == sum(end) and abs(start[0]-end[0]) == 1
            live[t] = end
        else:
            first,second = step['carry']
            p,q = live.pop(first),live.pop(second)
            assert p == q and sum(end) == sum(p)+1
            assert sum(abs(d-e) for d,e in zip(p,end)) == 1
            t = f'm{next_id}'
            next_id += 1
            assert owners[first].isdisjoint(owners[second])
            owners[t] = owners.pop(first) | owners.pop(second)
            live[t] = end
        assert sum(2**x * 2**y for x,y in live.values()) == a*b
    assert set().union(*owners.values()) == original
    assert sum(map(len, owners.values())) == len(original)
    assert live == log['claim']['counters']
    # Read the continuous lower and left edge by physical cell order.
    edge = [[i,0] for i in range(n)] + [[n-1,j] for j in range(1,n)]
    edge_counts = [sum(cell == e for cell in live.values()) for e in edge]
    assert sum(edge_counts) == len(live)
    value = int(''.join(str(int(bool(c))) for c in reversed(edge_counts)), 2)
    if any(c > 1 for c in edge_counts):
        assert max(edge_counts[:-1],default=0) <= 1 and edge_counts[-1] > 1
        state = 'overflow'
    else:
        assert value == a*b
        state = 'canonical'
    assert log['claim']['state'] == state
    return state, edge_counts
