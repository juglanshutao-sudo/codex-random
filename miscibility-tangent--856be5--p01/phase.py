"""Command line entry point for equilibrium queries and reproducible scans."""
import argparse
import csv
import json
from pathlib import Path
from thermo import Hull, validate

CHIS = [1.8, 2., 2.01, 2.1, 2.5, 3.5]
NODES = [51, 201, 801]
BULKS = [.2, .5, .8]


def csv_write(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def study(chis, sizes, bulks, out):
    for chi in chis:
        for nodes in sizes:
            for x in bulks:
                validate(chi, nodes, x)
    from figure import phase_figure
    summaries, samples, curves = [], [], []
    selected = min(chis, key=lambda v: abs(v-2.5))
    for chi in chis:
        for nodes in sizes:
            model = Hull(chi, nodes)
            summaries.append(model.summary())
            if chi == selected and nodes == max(sizes):
                figure_model = model
            for x in bulks:
                q = model.bulk(x)
                for source in ("grid", "continuous"):
                    samples.append({"chi":chi, "nodes":nodes, "bulk":x, "model":source,
                                    "homogeneous_state":q["homogeneous_state"], **q[source]})
            vertices = set(model.indices)
            for i, (x, f) in enumerate(zip(model.grid, model.energy)):
                curves.append(dict(chi=chi,nodes=nodes,index=i,x=x,f_minus_center=f,
                                   hull_vertex=int(i in vertices)))
    out.mkdir(parents=True, exist_ok=True)
    csv_write(out/"boundaries.csv",summaries)
    csv_write(out/"queries.csv",samples)
    csv_write(out/"grid.csv",curves)
    phase_figure(out/"phase-map.png", chis, figure_model, bulks[0])
    (out/"config.json").write_text(json.dumps(dict(chi=chis,nodes=sizes,bulk=bulks),indent=2)+"\n")
    print(f"{len(summaries)} cases, {len(samples)} equilibrium records, {len(curves)} sampled compositions → {out}")


def run():
    parser = argparse.ArgumentParser(description="Compare a regular-solution convex hull with the continuous common tangent.")
    subs = parser.add_subparsers(dest="cmd", required=True)
    q = subs.add_parser("query", help="Equilibrium at one arbitrary bulk composition")
    q.add_argument("--chi", type=float, required=True)
    q.add_argument("--nodes", type=int, default=201)
    q.add_argument("--bulk", type=float, required=True)
    s = subs.add_parser("study", help="Cartesian parameter scan with raw CSVs and a phase diagram")
    s.add_argument("--chi", type=float, nargs="+", default=CHIS)
    s.add_argument("--nodes", type=int, nargs="+", default=NODES)
    s.add_argument("--bulk", type=float, nargs="+", default=BULKS)
    s.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.cmd == "query":
            model = Hull(args.chi, args.nodes)
            print(json.dumps({"boundaries":model.summary(), **model.bulk(args.bulk)}, indent=2, allow_nan=False))
        else:
            study(list(dict.fromkeys(args.chi)), list(dict.fromkeys(args.nodes)), list(dict.fromkeys(args.bulk)), args.out)
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    run()
