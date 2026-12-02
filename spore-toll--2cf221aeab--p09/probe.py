"""Regenerate core-probe measurements without writing to the repository."""
from spore import generate
import json

if __name__ == '__main__':
    for tier in (1,2,3):
        for seed in range(5):
            b=generate(seed,tier)
            route=b.solve()
            print(json.dumps(dict(seed=seed,tier=tier,turns=len(route),
                                  openings=b.opening_report(),replayed=b.replay(route)['won'])))
