"""Reproduce the paired study defined in PROTOCOL.md. NumPy is the sole dependency."""
import argparse
import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from nyquist import Loop, estimate, reference, score
from run import table


def draw(summary, path):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 365" role="img" aria-label="Outcomes by budget">',
             '<rect width="800" height="365" fill="#fff"/>',
             '<g font-family="DejaVu Sans, sans-serif" fill="#152e35">',
             '<text x="24" y="36" font-size="24">Near resonance: unstable, damping ≤ 0.01</text>',
             '<text x="24" y="62" font-size="15">64 paired cases per row. Counts include undecided outcomes.</text>']
    colors = {"correct":"#156b62","wrong":"#b9423b","undecided":"#e4bb71"}
    for i, budget in enumerate((24,48,96)):
        for j, method in enumerate(("fixed","adaptive")):
            y = 92 + i*73 + j*28
            counts = summary[f"{budget}_{method}"]
            parts.append(f'<text x="24" y="{y+14}" font-size="14">{budget} · {method}</text>')
            x = 148
            for key, color in colors.items():
                v = counts.get(key, 0)
                width = 560*v/64
                if v:
                    parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="20" fill="{color}"><title>{key}: {v}</title></rect>')
                    if width > 28:
                        parts.append(f'<text x="{x+width/2}" y="{y+15}" text-anchor="middle" fill="{"#222" if key=="undecided" else "white"}" font-size="14">{v}</text>')
                x += width
    for i, (key,color) in enumerate(colors.items()):
        x = 148 + i*154
        parts.append(f'<rect x="{x}" y="326" width="14" height="14" fill="{color}"/><text x="{x+20}" y="339" font-size="15">{key}</text>')
    path.write_text("\n".join(parts+["</g></svg>"])+"\n")


def systems(seed):
    rng = random.Random(seed)
    for block in range(16):
        w = 10**rng.uniform(-.55,.55)
        a = w*10**rng.uniform(-.65,.65)
        for zeta in (0.001,0.01,0.08,0.30):
            d = np.polymul([1,a], [1,2*zeta*w,w*w])
            loop = Loop.build([1], d)
            kc = d[1]*d[2] - d[3]
            radius = 40*max(1., w, a, max(abs(c) for c in d[1:])**(1/2))
            low = w/137
            for ratio in (.92,1.02,1.4):
                k = float(kc*ratio)
                yield block,w,a,zeta,ratio,kc,k,low,radius,loop


def study(out):
    out.mkdir(parents=True, exist_ok=True)
    rows, cell, primary = [], defaultdict(Counter), defaultdict(Counter)
    diffs = defaultdict(int)
    for block,w,a,zeta,ratio,kc,k,low,radius,loop in systems(27411):
        for budget in (24,48,96):
            pair = {}
            for method in ("fixed","adaptive"):
                r, _ = estimate(loop, k, low, radius, budget, method)
                truth = reference(loop, k)
                outcome = score(r,truth)
                assert r["evaluations"] == budget and truth == (2 if ratio>1 else 0)
                rows.append(dict(block=block,omega=w,a=a,zeta=zeta,ratio=ratio,kcrit=kc,
                                 numerator="[1]",denominator=json.dumps(loop.d.tolist()),omega_min=low,radius=radius,
                                 **r,reference_z=truth,outcome=outcome))
                cell[budget,method,zeta,ratio][outcome] += 1
                pair[method] = (outcome=="correct")
                if zeta <= .01 and ratio > 1:
                    primary[f"{budget}_{method}"][outcome] += 1
            if zeta<=.01 and ratio>1 and budget==48:
                diffs[block] += int(pair["adaptive"]) - int(pair["fixed"])
    table(out/"trials.csv", rows, list(rows[0]))
    cells = [dict(budget=b,method=m,zeta=z,ratio=r,correct=c["correct"],wrong=c["wrong"],undecided=c["undecided"])
             for (b,m,z,r),c in sorted(cell.items())]
    table(out/"cells.csv", cells, list(cells[0]))
    pos, neg = sum(v>0 for v in diffs.values()), sum(v<0 for v in diffs.values())
    n = pos+neg
    pval = min(1., 2*sum(math.comb(n,j) for j in range(min(pos,neg)+1))/2**n)
    delta = (primary["48_adaptive"]["correct"]-primary["48_fixed"]["correct"])/64
    summary = dict(seed=27411,rows=len(rows),pairs=len(rows)//2,primary=dict(primary),paired_delta=delta,
                   threshold=.1,threshold_met=delta>=.1,block_net_correct=list(diffs.values()),
                   two_sided_block_sign_p=pval)
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    draw(primary,out/"outcomes.svg")
    print(json.dumps(summary,indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=Path("evidence/v1"))
    study(cli.parse_args().out)
