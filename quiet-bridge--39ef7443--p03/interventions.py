"""Locate information about a binary sign under matched interventions."""
import argparse
import json
from pathlib import Path

import numpy as np

from quietbridge import FAMILIES, METHODS, Transform, generator, packets, simulate_oracle
from study import CHECKPOINTS, LEVELS, csvout, evaluate, setup

MODES = ("half", "bridge_only", "fixed_bridge", "no_bridge")


def interventions(family, seed, gap, level):
    original = packets(family, gap, level, seed)
    fixed = packets(family, gap, level, seed, flip="packet")
    bridge = np.zeros_like(original.plus)
    midpoint = len(bridge)//2
    section = slice(midpoint-gap//2, midpoint+gap//2)
    bridge[section] = original.plus[section]
    marker = bridge.copy()
    marker[midpoint:] *= -1
    return ((original.plus, original.minus), (bridge, marker), (fixed.plus, fixed.minus),
            (original.plus-bridge, original.minus-marker))


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    tr = Transform(128,32,"gaussian")
    raw, frames, blind = [], [], []
    for family_index, family in enumerate(FAMILIES):
        for level_index, level in enumerate(LEVELS):
            signs = np.resize([-1,1],8)
            generator(family_index*4+level_index, 812).shuffle(signs)
            for seed, sign in enumerate(signs):
                pairs = interventions(family,seed,192,level)
                first_difference = None
                for index, ((x,z), mode) in enumerate(zip(pairs,MODES)):
                    a, b = abs(tr.analysis(x)), abs(tr.analysis(z))
                    delta = a-b
                    if index==0:
                        first_difference = delta
                    stream = generator(((family_index*4+level_index)*8+seed)*4+index, 813)
                    d, tie, p, errors = simulate_oracle(a,b,.03,128,stream)
                    facts = dict(family=family,seed=seed,bridge=level,mode=mode)
                    centers = np.flatnonzero(np.any(delta!=0, axis=1))*tr.hop
                    raw.append(dict(**facts, distance=d, tie=int(tie), predicted=p,
                                    errors=errors, draws=128, affected_frames=len(centers),
                                    max_delta_difference_from_half=float(abs(delta-first_difference).max())))
                    # Nominal sample intervals are half open; list actual nonzero support too.
                    for center in centers:
                        lo, hi = int(center)-64, int(center)+64
                        occupied = np.flatnonzero((x[lo:hi]!=0) | (z[lo:hi]!=0))+lo
                        frames.append(dict(**facts,center=int(center),start=lo,stop=hi,
                                           first_nonzero=int(occupied.min()),last_nonzero=int(occupied.max()),
                                           left_packet_samples=int(sum(occupied<416)),
                                           bridge_samples=int(sum((occupied>=416)&(occupied<608))),
                                           right_packet_samples=int(sum(occupied>=608)),
                                           frame_distance=float(np.linalg.norm(delta[center//32]))))
                pkt, _, _, actual, y, _, _, _, decision = setup(
                    seed,family,192,level,.03,"steady",tr,int(sign),flip="packet")
                for method in METHODS:
                    for row, _ in evaluate(tr,pkt,actual,y,int(sign),method,seed,CHECKPOINTS):
                        blind.append(dict(family=family,seed=seed,bridge=level,sign=int(sign),
                                          oracle_correct=int(decision==sign),method=method,**row))
    csvout(out/"templates.csv", raw)
    csvout(out/"frames.csv", frames)
    csvout(out/"fixed-reconstruction.csv", blind)
    summary = []
    for level in LEVELS:
        for mode in MODES:
            subset = [r for r in raw if r["bridge"]==level and r["mode"]==mode]
            summary.append(dict(bridge=level, mode=mode, templates=len(subset),
                                mean_d=float(np.mean([r["distance"] for r in subset])),
                                mean_p=float(np.mean([r["predicted"] for r in subset])),
                                mc_errors=sum(r["errors"] for r in subset),
                                mc_total=sum(r["draws"] for r in subset),
                                max_delta_difference_from_half=max(r["max_delta_difference_from_half"] for r in subset)))
    csvout(out/"summary.csv", summary)
    print(json.dumps(dict(template_rows=len(raw), changed_frame_rows=len(frames),
                          fixed_bridge_checkpoints=len(blind)),indent=2))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
