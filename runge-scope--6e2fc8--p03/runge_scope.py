#!/usr/bin/env python3
"""Measure one-dimensional interpolation on paired samples and perturbations."""
import argparse
import csv
import gzip
import io
import json
import math
import platform
import random
import tempfile
from contextlib import ExitStack
from pathlib import Path

from interpolation import FUNCTIONS, decimal_reference, dot, make_basis, nodes


def csv_table(stack, folder, name, header):
    if name.endswith('.gz'):
        binary = stack.enter_context((folder/name).open('wb'))
        compressed = stack.enter_context(gzip.GzipFile(filename='', fileobj=binary, mode='wb', mtime=0))
        stream = stack.enter_context(io.TextIOWrapper(compressed, encoding='utf8', newline=''))
    else:
        stream = stack.enter_context((folder/name).open('w', encoding='utf8', newline=''))
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(header.split())
    return writer.writerow


def perturbation(n, seed, amplitude):
    rng = random.Random(seed)
    values = [rng.uniform(-1, 1) for _ in range(n)]
    peak = max(map(abs,values))
    return [amplitude*(v/peak) for v in values]


def experiment(args, folder):
    grid = [(2*i-args.grid+1)/(args.grid-1) for i in range(args.grid)]
    edge = [j for j,x in enumerate(grid) if abs(x) >= 0.8]
    interior = [j for j,x in enumerate(grid) if abs(x) < 0.8]
    with ExitStack() as stack:
        sample = csv_table(stack,folder,'samples.csv','n layout function seed i x clean noisy delta')
        profile = csv_table(stack,folder,'profiles.csv.gz','n layout method function x truth estimate error')
        measure = csv_table(stack,folder,'clean.csv','n layout method function edge_max edge_x inner_max global_max decimal_at_edge_peak float_at_edge_peak evaluation_gap')
        noise = csv_table(stack,folder,'noise.csv','n layout method function seed input_norm edge_response edge_gain edge_gain_x edge_noisy_error')
        witness = csv_table(stack,folder,'witness.csv','n layout method edge_lambda x signs attained decimal_attained')
        for n in args.nodes:
            perturb = {s:perturbation(n,s,args.noise) for s in args.seeds}
            for layout in args.layouts:
                xs = nodes(layout,n)
                for name in args.functions:
                    ys = list(map(FUNCTIONS[name],xs))
                    for seed,delta in perturb.items():
                        for i,(x,y,e) in enumerate(zip(xs,ys,delta)):
                            obs = y+e
                            sample([n,layout,name,seed,i,x,y,obs,obs-y])
                for kind in ('fh','polynomial','linear'):
                    label = f'fh{args.degree}' if kind == 'fh' else kind
                    key = [n,layout,label]
                    basis = make_basis(xs,kind,args.degree)
                    rows = [basis(x) for x in grid]
                    lambdas = [math.fsum(map(abs,row)) for row in rows]
                    w = max(edge,key=lambdas.__getitem__)
                    signs = [-1. if b < 0 else 1. for b in rows[w]]
                    certificate = decimal_reference(xs,signs,grid[w],kind,args.degree)
                    witness(key+[lambdas[w],grid[w],''.join('-' if s<0 else '+' for s in signs),dot(rows[w],signs),certificate])
                    for name in args.functions:
                        fn = FUNCTIONS[name]
                        ys = list(map(fn,xs))
                        truth = list(map(fn,grid))
                        estimates = [dot(row,ys) for row in rows]
                        errors = [abs(v-y) for v,y in zip(estimates,truth)]
                        for x,y,v,err in zip(grid,truth,estimates,errors):
                            profile(key+[name,x,y,v,err])
                        k = max(edge,key=errors.__getitem__)
                        ref = decimal_reference(xs,ys,grid[k],kind,args.degree)
                        from decimal import Decimal
                        gap = abs(Decimal.from_float(estimates[k])-ref)
                        measure(key+[name,errors[k],grid[k],max(errors[j] for j in interior),max(errors),ref,estimates[k],gap])
                        for seed,delta in perturb.items():
                            noisy = [y+e for y,e in zip(ys,delta)]
                            real_delta = [v-y for v,y in zip(noisy,ys)]
                            norm = max(map(abs,real_delta))
                            # Linearity isolates data perturbation from binary64 evaluation error.
                            responses = [abs(dot(rows[j], real_delta)) for j in edge]
                            peak = max(range(len(edge)),key=responses.__getitem__)
                            j = edge[peak]
                            worst = max(abs(dot(rows[t],noisy)-truth[t]) for t in edge)
                            noise(key+[name,seed,norm,responses[peak],responses[peak]/norm if norm else None,grid[j],worst])
    config = {k:v for k,v in vars(args).items() if k != 'out'}
    (folder/'run.json').write_text(json.dumps({'schema':1,'parameters':config,'python':platform.python_version(),
        'precision_digits':70, 'edge':'abs(x) >= 0.8','grid':'inclusive uniform [-1,1]'},indent=2)+'\n')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--nodes',nargs='+',type=int,default=[9,17,33,41],metavar='N')
    p.add_argument('--layouts',nargs='+',choices=['uniform','lobatto'],default=['uniform','lobatto'])
    p.add_argument('--functions',nargs='+',choices=FUNCTIONS,default=list(FUNCTIONS))
    p.add_argument('--degree',type=int,default=3,help='local FH degree; must be smaller than every N')
    p.add_argument('--seeds',type=int,nargs='+',default=[7,23,101])
    p.add_argument('--noise',type=float,default=1e-6,help='absolute amplitude of normalized uniform perturbations')
    p.add_argument('--grid',type=int,default=1001,help='number of query points, including both endpoints')
    p.add_argument('--out',type=Path,required=True,help='new output directory')
    a = p.parse_args(argv)
    if not all(3 <= n <= 49 for n in a.nodes) or not 0 <= a.degree < min(a.nodes):
        p.error('need 3 <= N <= 49 and 0 <= degree < min(N)')
    if not 33 <= a.grid <= 8193 or not 0 <= a.noise <= 1:
        p.error('need 33 <= grid <= 8193 and 0 <= noise <= 1')
    if any(len(seq)!=len(set(seq)) for seq in [a.nodes,a.seeds,a.functions,a.layouts]):
        p.error('duplicate condition in input')
    if a.out.exists():
        p.error('choose a new output directory')
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.out.parent) as tmp:
        stage = Path(tmp)/'experiment'
        stage.mkdir()
        experiment(a,stage)
        stage.rename(a.out)
    print(f'{a.out}: {len(a.nodes)*len(a.layouts)*len(a.functions)*3} clean conditions, {a.grid} grid points each')


if __name__ == '__main__':
    main()
