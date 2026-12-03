"""星缘与半径 · 离线实验入口。"""
import argparse
import csv
import json
from math import hypot
from pathlib import Path
from applicability import precision_rows, radius_interval, small_planet_rows, small_summary
from reference import strip_reference
from transit import central_depth, geometry, measure, radial_quadrature, ring_depth, uniform_depth


def write_csv(path, rows):
    rows = iter(rows)
    first = next(rows)
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=first)
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)


def sweep():
    for k in (.04,.08,.16):
        for u in (0.,.3,.6,.9):
            for b in sorted(set([j/100 for j in range(121)]+[1-k,1+k])):
                yield measure(k,b,u,64)


def curves():
    for b in (0.,.75,.97):
        for j in range(-120,121):
            x = j/100
            z = hypot(b,x)
            yield dict(b=b,k=.08,u=.6,x=x,z=z,geometry=geometry(z,.08),
                       flux_limb=1-ring_depth(z,.08,.6),flux_uniform=1-uniform_depth(z,.08))


def convergence():
    cases = [(0,.08,.6),(.75,.08,.6),(.92,.08,0),(.97,.08,.6),
             (.97,.08,0),(1.079,.08,1),(1.08,.08,.6),(1.1,.08,.6)]
    for b,k,u in cases:
        ref = strip_reference(b,k,u)
        analytic = central_depth(k,u) if b == 0 else uniform_depth(b,k) if u == 0 else None
        for n in (16,32,64,128,256):
            depth = radial_quadrature(b,k,u,n)
            yield dict(b=b,k=k,u=u,n=n,ring=depth,strip=ref,analytic=analytic,
                       ring_minus_strip_ppm=1e6*(depth-ref),
                       ring_minus_analytic_ppm=None if analytic is None else 1e6*(depth-analytic))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    cmds = p.add_subparsers(dest='action',required=True)
    m = cmds.add_parser('measure',help='指定一条凌星弦，输出中点反演 JSON')
    for key,default in [('k',.08),('b',.97),('u',.6)]:
        m.add_argument('--'+key,type=float,default=default)
    m.add_argument('--n',type=int,default=64)
    m.add_argument('--precision-ppm',type=float,help='按指定的深度半宽反推相容半径区间')
    d = cmds.add_parser('demo',help='重建光变、参数扫描、数值收敛 CSV')
    d.add_argument('--out',default='results',type=Path)
    args = p.parse_args()
    if args.action == 'measure':
        try:
            result = measure(args.k,args.b,args.u,args.n)
            if args.precision_ppm is not None:
                if result['inference_status'] == 'precision_limit':
                    raise ValueError('深度已触及数值精度边界，不能构造观测误差区间')
                result['measurement'] = radius_interval(args.b,result['depth'],args.precision_ppm)
        except ValueError as exc:
            p.error(str(exc))
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    else:
        args.out.mkdir(exist_ok=True,parents=True)
        for name, rows in [('sweep',sweep()),('curves',curves()),('convergence',convergence())]:
            write_csv(args.out/(name+'.csv'),rows)
        small = list(small_planet_rows())
        write_csv(args.out/'small_planet.csv',small)
        write_csv(args.out/'small_summary.csv',small_summary(small))
        write_csv(args.out/'precision.csv',precision_rows())
        for b,u in [(0,.6),(.97,.6),(.97,0.),(1.08,.6)]:
            row = measure(.08,b,u,64)
            bias = row['bias_pct']
            msg = f'{bias:+.4f}%' if bias is not None else f"非唯一 k ∈ [{row['k_low']:.3f}, {row['k_high']:.3f}]"
            print(f"b={b:.2f}  u={u:.1f}  深度 {row['depth']*1e6:9.3f} ppm  同几何半径偏差 {msg}")

if __name__ == '__main__':
    main()
