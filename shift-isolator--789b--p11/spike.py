"""V0: isolate the path-length and branch-precision risks before building the case queue."""
import json
from pathlib import Path
from sklearn.ensemble import IsolationForest
from isolator import expected, single, walk


def run():
    matrix = [[0.0], [0.0], [0.0], [1.0], [2.0], [7.0], [7.0], [7.0]]
    ref = IsolationForest(n_estimators=1, max_samples=8, random_state=7).fit(matrix)
    t = ref.estimators_[0].tree_
    nodes = [[int(t.n_node_samples[i])] if t.children_left[i] < 0 else
             [int(t.feature[i]), float(t.threshold[i]), int(t.children_left[i]), int(t.children_right[i])]
             for i in range(t.node_count)]
    cases = []
    for x in [0.0, float(t.threshold[0]), 2.0, 7.0]:
        length, path = walk(nodes, [single(x)], True)
        native = float(-ref.score_samples([[x]])[0])
        portable = 2 ** (-length / expected(8))
        assert abs(native - portable) < 1e-14
        cases.append(dict(value=x, native=native, portable=portable, leaf=path['leaf'],
                          edges=path['depth'], size=path['size'], correction=path['correction']))
    assert any(c['size'] > 1 for c in cases)
    return {'test': 'synthetic duplicate and threshold probe', 'nodes': nodes, 'cases': cases}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
