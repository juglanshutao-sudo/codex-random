"""Reproducible fictional 178 × 65 m walking network. No geographic origin."""
import random


def demo_data(seed=41621, sigma=5.0):
    nodes = {'a':[0,0], 'b':[80,0], 'c':[160,5], 'd':[0,12],
             'e':[80,13], 'f':[160,17], 'g':[90,58], 'h':[-18,6]}
    edges = {'lower0':['a','b'], 'lower1':['b','c'], 'upper0':['d','e'],
             'upper1':['e','f'], 'bridge':['b','e'], 'east':['c','f'],
             'westLo':['h','a'], 'westUp':['h','d'], 'spur':['e','g']}
    walks = [
        ['h','a','b','c','f'], ['h','d','e','f'], ['c','b','e','g'],
        ['g','e','b','a','h'], ['d','e','f','c'], ['c','f','e','d','h'],
        ['g','e','f','c','b'], ['a','b','e','d'], ['f','e','b','c']]
    lookup = {frozenset(pair): name for name,pair in edges.items()}
    traces = []
    for split,count,start in [('train',24,0), ('test',18,40000)]:
        for k in range(count):
            rng = random.Random(seed + start + k)
            route = walks[k % len(walks)]
            points = []
            for u,v in zip(route,route[1:]):
                p,q = nodes[u], nodes[v]
                n = max(2, round(((q[0]-p[0])**2+(q[1]-p[1])**2)**.5 / rng.uniform(6,10)))
                for i in range(n):
                    t = (i+rng.uniform(.12,.88))/n
                    x = p[0]+t*(q[0]-p[0])+rng.gauss(0,sigma)
                    y = p[1]+t*(q[1]-p[1])+rng.gauss(0,sigma)
                    points.append({'x':round(x,3), 'y':round(y,3), 'label':lookup[frozenset((u,v))]})
            traces.append({'id':f'{split}-{k:03}', 'split':split,'source':'synthetic-walk-v1', 'points':points})
    # A single flagged annotation error is reproducible for the correction exercise.
    # Select a lower0 point, leaving the RNG distribution intact.
    i = next(i for i,p in enumerate(traces[0]['points']) if p['label']=='lower0')
    traces[0]['points'][i]['label'] = 'upper0'
    return {'format':1, 'units':'m','network':{'nodes':nodes,'edges':edges}, 'traces':traces,
            'source':{'kind':'synthetic', 'seed':seed,'noise_sd_m':sigma,'coordinates':'local metres',
                      'annotation_exercise':{'trace':'train-000','index':i,'verified_label':'lower0'}},
            'edits':[]}
