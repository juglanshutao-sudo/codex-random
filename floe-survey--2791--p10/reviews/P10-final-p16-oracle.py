"""Independent seed-9 oracle. Transcribed from the CLI map, no floe engine imports."""
from collections import deque

EDGES = set("AB BC CD AE CG DH EF FG EI FJ GK HL IJ JK".split())
SAMPLES = dict(A=5,C=3,F=7,H=4,J=8)


def unused_exits(path):
    used = {''.join(sorted(pair)) for pair in zip(path, path[1:])}
    return sorted(e.replace(path[-1], '') for e in EDGES-used if path[-1] in e)


def food(path):
    return 6 - (len(path)-1) + 2*len(set(path) & {'B','D'})


def sample_value(path):
    return sum(v for station, v in SAMPLES.items() if station in path)


def outcomes(prefix):
    queue = deque([prefix])
    while queue:
        trace = queue.popleft()
        if trace[-1] == 'E':
            n = len(set(trace) & SAMPLES.keys())
            yield (trace, 'returned' if n>=2 else 'short',sample_value(trace)+food(trace) if n>=2 else 0)
        elif food(trace) <= 0:
            yield (trace, 'empty',0)
        else:
            options = unused_exits(trace)
            if not options:
                yield (trace, 'stranded',0)
            queue.extend(trace+s for s in options)


if __name__ == '__main__':
    before = 'EABC'
    print('start', before, 'food', food(before), 'unused exits', unused_exits(before))
    for action in unused_exits(before):
        prefix = before+action
        leaves = list(outcomes(prefix))
        wins = sorted(((score, path) for path, state, score in leaves if state == 'returned'),reverse=True)
        print(action, 'food after', food(prefix), 'terminals', len(leaves), 'winning routes', wins)
        if action == 'D':
            assert wins == []
        else:
            assert wins[0][0] == 23 and (23,'EABCGFJIE') in wins
    for path in ('EABCDHL','EAB','EABCGFE'):
        print(path, 'value',sample_value(path),'food',food(path),'remaining exits',unused_exits(path))
