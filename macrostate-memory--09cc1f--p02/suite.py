"""Fixed grid, raw paired rows, decision details, and two dependency-free SVG tables."""
import csv
import itertools
import json
import statistics
from pathlib import Path
import numpy as np
from experiment import one_seed
from model import ensemble_triples, generated, initial_distribution, stationary_diagnostics, theory

LENGTHS = [100, 1000, 10000]
SEEDS = range(20261202, 20261218)
GRID = list(itertools.product([.05,.4,1.], [0.,.45,.9], [.2,.5]))


def save_csv(path, records):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def draw(path, rows, initial):
    # A table with signed numbers is still legible when printed in monochrome.
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 685" role="img">',
             f'<title>Order-two gain by training size, {initial} start</title>',
             '<rect width="820" height="685" fill="#fff"/>',
             '<g font-family="sans-serif" fill="#17354a">',
             f'<text x="25" y="34" font-size="25">{initial.capitalize()} start</text>',
             '<text x="25" y="62" font-size="14">Held-out order-one minus order-two loss (nat / target), mean of 16 paired seeds</text>',
             '<text x="25" y="94">Mix</text><text x="105" y="94">Contrast</text><text x="210" y="94">Balance</text>']
    for col,n in enumerate(LENGTHS):
        lines.append(f'<text x="{380+150*col}" y="94" text-anchor="middle">N = {n:,}</text>')
    for row, params in enumerate(GRID):
        y = 121+row*29
        for x,value in zip([25,105,210], params):
            lines.append(f'<text x="{x}" y="{y}">{value:g}</text>')
        for col,n in enumerate(LENGTHS):
            r = rows[initial,params,n]
            val, wins = r["gain"],r["wins"]
            color = "#afe0cc" if wins >= 13 else "#f5c6ad" if wins <= 3 else "#e8eef2"
            x = 312+col*150
            lines.extend([f'<rect x="{x}" y="{y-19}" width="138" height="25" rx="3" fill="{color}"/>',
                          f'<text x="{x+69}" y="{y}" text-anchor="middle">{val:+.5f}</text>'])
    lines += ['<text x="25" y="665" font-size="14">Green: ≥13 seeds favor order two. Orange: ≥13 favor order one. Gray: mixed.</text></g></svg>']
    path.write_text("\n".join(lines)+"\n")


def run_suite(out):
    out = Path(out)
    out.mkdir(parents=True,exist_ok=True)
    raw, summary, indexed, gains = [], [], {}, {}
    train_paths = np.empty((len(GRID), 2, len(SEEDS), 400, 4), dtype=np.uint8)
    test_paths = np.empty((len(GRID), 2, len(SEEDS), 192, 4), dtype=np.uint8)
    for grid_idx,params in enumerate(GRID):
        m,d,b = params
        p,g = generated(*params)
        diag = stationary_diagnostics(p,g)
        for start_idx,initial in enumerate(["stationary","point"]):
            rho = initial_distribution(initial,p)
            exact = theory(ensemble_triples(p,g,rho,[1]*25))
            for seed_idx,seed in enumerate(SEEDS):
                slot = grid_idx,start_idx,seed_idx
                scores,_ = one_seed(p,g,rho,LENGTHS,seed,archive=(train_paths[slot],test_paths[slot]))
                for row in scores:
                    raw.append({"mix":m,"contrast":d,"balance":b,"initial":initial,**row})
                    gains.setdefault((initial,params,row["n"]),[]).append(row["gain"])
            for n in LENGTHS:
                key = initial,params,n
                subset = raw[-len(SEEDS)*len(LENGTHS):]
                subset = [r for r in subset if r["n"] == n]
                values = gains[key]
                record = {"mix":m,"contrast":d,"balance":b,"initial":initial,"n":n,
                          "stationary_ck":diag["ck_max"],"stationary_cmi":diag["cmi"],
                          "exit_spread":diag["exit_spread"],"episode_cmi":exact["cmi"],
                          "wins":sum(v>0 for v in values),"losses":sum(v<0 for v in values),
                          "gain_sd":statistics.stdev(values)}
                for k in ["loss1","loss2","filter","gain","population1","population2","unseen_histories"]:
                    record[k] = statistics.mean(r[k] for r in subset)
                indexed[key] = record
                summary.append(record)
    h1 = []
    for params in GRID:
        short,long = [indexed["stationary",params,n] for n in (100,10000)]
        if params[0]==.05 and short["stationary_cmi"]>1e-8 and short["losses"]>=13 and long["wins"]>=13:
            h1.append({"params":params,"short_wins_order1":short["losses"],"long_wins_order2":long["wins"],
                       "short_gain":short["gain"],"long_gain":long["gain"]})
    h2 = []
    for n in LENGTHS:
        for a,b in itertools.permutations(GRID,2):
            left,right = indexed["stationary",a,n],indexed["stationary",b,n]
            if left["stationary_ck"] - right["stationary_ck"] <= 1e-7:
                continue
            opposite = sum(x < y for x,y in zip(gains["stationary",a,n],gains["stationary",b,n]))
            if opposite >= 13 and left["gain"]<right["gain"]:
                h2.append({"n":n, "greater_ck_params":a, "smaller_ck_params":b, "paired_count":opposite,
                           "ck":[left["stationary_ck"],right["stationary_ck"]],
                           "gains":[left["gain"],right["gain"]]})
    controls = [r for r in summary if r["contrast"]==0]
    err = max(abs(r["episode_cmi"]) for r in controls)
    if err >= 1e-12:
        raise ArithmeticError("strong-lumpability control failed")
    decisions = {"h1_witnesses":h1,"h2_witnesses":h2,"control_max_abs_episode_cmi":err,
                 "raw_rows":len(raw),"summary_rows":len(summary),"params_order":["mix","contrast","balance"]}
    np.savez_compressed(out/"paths.npz", train=train_paths, test=test_paths, grid=GRID,
                        starts=["stationary","point"], seeds=list(SEEDS), observations=27)
    save_csv(out/"paired.csv",raw)
    save_csv(out/"summary.csv",summary)
    (out/"decisions.json").write_text(json.dumps(decisions,indent=2,allow_nan=False)+"\n")
    for initial in ["stationary","point"]:
        draw(out/f"{initial}.svg",indexed,initial)
    print(f"{len(raw)} paired rows, {len(summary)} cells, H1 witnesses={len(h1)}, H2 witnesses={len(h2)}, control error={err:.3g}")
