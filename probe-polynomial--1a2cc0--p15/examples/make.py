"""Generate the supplied black-box inputs by direct monomial evaluation."""
import argparse
import json
from pathlib import Path


def emit(folder, name, p, g, exponents, budget, coefficients, held, change=False):
    def oracle(x):
        return sum(a*pow(x, e, p) for e, a in coefficients) % p
    field = dict(p=p, g=g, exponents=exponents, max_terms=budget,
                 train=[[pow(g,k,p),oracle(pow(g,k,p))] for k in range(2*budget)],
                 holdout=[[x,oracle(x)] for x in held])
    if change:
        field["holdout"][-1][1] = (field["holdout"][-1][1]+1) % p
    (folder/(name+".json")).write_text(json.dumps(field, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--out", type=Path, required=True)
    folder = args.parse_args().out
    folder.mkdir(parents=True, exist_ok=True)
    terms = [(0, 9), (7, 11), (18, 6)]
    emit(folder,"observations",29,2,[0,20],3,terms,[0,7,5])
    emit(folder,"one-changed",29,2,[0,20],3,terms,[0,7,5],True)
    emit(folder,"over-budget",7,3,[0,3],1,[(0,5),(1,3),(2,1)],[0,2])
    emit(folder,"alias",7,6,[0,3],1,[(1,4)],[0,2])
