"""Counterfactual score: reflect all grains horizontally, then change just the seed."""
import json
import numpy as np

from music import compile_score, pcm
from perform import read


def compare():
    score = read('score.json')
    normal = compile_score(score)
    mirror = compile_score(dict(score,orientation='mirror'))
    n = score['size']
    count = 0
    for a,b in zip(normal['drops'],mirror['drops'],strict=True):
        assert [n-1-a['xy'][0],a['xy'][1]] == b['xy']
        for left,right in zip(a['waves'],b['waves'],strict=True):
            assert sorted(n*(i//n) + n-1-i%n for i in left['sites']) == right['sites']
            assert [left[k] for k in ('at','lost','before','after')] == [
                    right[k] for k in ('at','lost','before','after')]
            for v,w in zip(left['voices'],right['voices'],strict=True):
                assert v['midi'] == w['midi'] and abs(1-v['pan']-w['pan']) < 1e-6
            count += 1
    delta = np.abs(pcm(normal)[:,::-1].astype(int) - pcm(mirror).astype(int))
    assert delta.max() <= 1
    alternate = compile_score(dict(score, seed=score['seed']+1))
    def depths(l):
        return [len(d['waves']) for d in l['drops']]
    return dict(mirror_waves=count, mirror_pcm_max_lsb=int(delta.max()),
                mirror_pcm_changed_values=int(np.count_nonzero(delta)),
                original_seed=normal['seed'], alternate_seed=alternate['seed'],
                original_depths=depths(normal), alternate_depths=depths(alternate),
                changed_deposits=sum(a!=b for a,b in zip(depths(normal),depths(alternate))))


if __name__ == '__main__':
    print(json.dumps(compare(),indent=2))
