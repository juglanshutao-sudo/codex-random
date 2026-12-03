"""Generate one benchmark workload as a portable CLI input."""
import argparse
import json

from workloads import FAMILIES, REGIMES, batches, instance, scenarios


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=9)
    parser.add_argument("--family", choices=FAMILIES, default="community")
    parser.add_argument("--regime", choices=REGIMES, default="tie")
    parser.add_argument("--seed", type=int, default=11)
    parser.add_argument("--location", choices=("within", "across"), default="within")
    parser.add_argument("--direction", choices=("up", "down"), default="down")
    parser.add_argument("--size", choices=("1", "16", "all"), default="16")
    parser.add_argument("--locality", choices=("near", "uniform"), default="near")
    parser.add_argument("--workload", choices=("small", "distinct", "repeat"),
                        help="use a held-out workload shape in place of --size and --locality")
    args = parser.parse_args()
    if not 8 <= args.n <= 64:
        parser.error("the generator supports 8 to 64 nodes")
    graph, labels = instance(args.n, args.family, args.regime, args.seed)
    wanted = (args.location, args.direction, args.size,
              "uniform" if args.size == "all" else args.locality)
    for location, direction, size, locality, update, queries in scenarios(graph, labels, args.seed):
        if (location, direction, size, locality) == wanted:
            if args.workload:
                queries = dict(batches(graph, args.seed))[args.workload]
            print(json.dumps(dict(n=args.n, edges=[[u, v, d["capacity"]]
                                                  for u, v, d in graph.edges(data=True)],
                                  update=update, queries=queries), indent=2))
            return
    raise RuntimeError("generator did not yield requested scenario")


if __name__ == "__main__":
    main()
