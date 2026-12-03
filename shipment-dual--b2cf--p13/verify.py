"""Check a shipment certificate against the original network, without solving it."""
import argparse
import json
from model import fields, integer, parse_network, read_json


class Rejected(ValueError):
    pass


def require(test, message):
    if not test:
        raise Rejected(message)


def integer_map(value, expected, label):
    require(isinstance(value, dict) and value.keys() == set(expected),
            f"{label} keys must exactly match the network")
    for key, number in value.items():
        integer(number, f"{label}[{key}]")


def check_optimum(net, certificate):
    fields(certificate, ("status", "flow", "cost", "potential"), "optimal certificate")
    flow, potential = certificate["flow"], certificate["potential"]
    integer_map(flow, (arc.name for arc in net.arcs), "flow")
    integer_map(potential, net.supplies, "potential")
    claimed = integer(certificate["cost"], "cost")
    balances = dict.fromkeys(net.supplies, 0)
    primal = 0
    dual = -sum(potential[v] * supply for v, supply in net.supplies.items())
    ledger = []
    for a in net.arcs:
        x = flow[a.name]
        require(a.lower <= x <= a.upper, f"{a.name}: flow {x} outside bounds")
        balances[a.tail] += x
        balances[a.head] -= x
        contribution = a.cost * x
        primal += contribution
        r = a.cost + potential[a.tail] - potential[a.head]
        forward_rc = r if x < a.upper else None
        reverse_rc = -r if x > a.lower else None
        require(forward_rc is None or forward_rc >= 0,
                f"{a.name}: negative forward residual reduced cost {r}")
        require(reverse_rc is None or reverse_rc >= 0,
                f"{a.name}: negative reverse residual reduced cost {-r}")
        dual += min(a.lower * r, a.upper * r)
        ledger.append({"arc": a.name, "from": a.tail, "to": a.head,
                       "lower": a.lower, "flow": x, "upper": a.upper,
                       "unit_cost": a.cost, "line_cost": contribution,
                       "forward_rc": forward_rc, "reverse_rc": reverse_rc})
    for node, supply in net.supplies.items():
        require(balances[node] == supply, f"{node}: net shipment {balances[node]} != {supply}")
    require(primal == claimed, f"recomputed cost {primal} != claimed {claimed}")
    require(primal == dual, f"duality gap {primal - dual}")
    return {"verified": "optimal", "cost": primal, "dual_bound": dual,
            "gap": primal - dual, "net_shipments": balances, "ledger": ledger}


def check_cut(net, certificate):
    fields(certificate, ("status", "reason", "inside"), "cut certificate")
    names = certificate["inside"]
    require(isinstance(names, list) and all(isinstance(v, str) for v in names),
            "inside must be a list of nodes")
    inside = set(names)
    require(len(names) == len(inside) and inside <= net.supplies.keys(),
            "duplicate or unknown cut node")
    outgoing = {a.name: a.upper for a in net.arcs if a.tail in inside and a.head not in inside}
    incoming = {a.name: a.lower for a in net.arcs if a.tail not in inside and a.head in inside}
    required = sum(net.supplies[v] for v in inside)
    permitted = sum(outgoing.values()) - sum(incoming.values())
    deficit = required - permitted
    require(deficit > 0, f"cut has no deficit: required {required}, permitted {permitted}")
    return {"verified": "infeasible", "reason": "cut", "inside": names,
            "outgoing_upper": outgoing, "incoming_lower": incoming,
            "required_net_out": required, "max_net_out": permitted, "deficit": deficit}


def verify(net, certificate):
    require(isinstance(certificate, dict), "certificate must be an object")
    if certificate.get("status") == "optimal":
        return check_optimum(net, certificate)
    require(certificate.get("status") == "infeasible", "unknown certificate status")
    if certificate.get("reason") == "cut":
        return check_cut(net, certificate)
    fields(certificate, ("status", "reason", "sum_supply"), "imbalance certificate")
    require(certificate["reason"] == "imbalance", "unknown infeasibility reason")
    total = sum(net.supplies.values())
    require(integer(certificate["sum_supply"], "sum_supply") == total and total != 0,
            "total supply does not prove an imbalance")
    return {"verified": "infeasible", "reason": "imbalance", "sum_supply": total}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("network", help="original network JSON file")
    parser.add_argument("certificate", help="certificate JSON file, or - for stdin")
    parser.add_argument("--details", action="store_true", help="emit independent audit as JSON")
    args = parser.parse_args()
    if args.network == args.certificate == "-":
        parser.error("only one input can use stdin")
    try:
        net = parse_network(read_json(args.network))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"invalid network: {exc}\n")
    try:
        result = verify(net, read_json(args.certificate))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"certificate rejected: {exc}\n")
    if args.details:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif result["verified"] == "optimal":
        print(f"verified optimal | cost={result['cost']} dual={result['dual_bound']} gap=0")
    elif result["reason"] == "cut":
        print(f"verified infeasible | required={result['required_net_out']} "
              f"max_net_out={result['max_net_out']} deficit={result['deficit']}")
    else:
        print(f"verified infeasible | sum_supply={result['sum_supply']}")


if __name__ == "__main__":
    main()
