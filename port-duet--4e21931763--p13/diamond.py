"""Construct and check a two-interaction commuting square on a user-supplied net."""
from netcore import (component_codes, digest, fields, fresh_ids, insist, normal_net,
                     normal_wires, pairs, reduce_pair, rulebook)


def leg(start, symbols, table, order):
    net = start
    created = {}
    states = []
    for tick, pair in enumerate(order, 1):
        available = pairs(net, table)[0]
        if pair not in available:
            return states, created
        key = tuple(sorted(net["nodes"][i] for i in pair))
        names = fresh_ids(net["nodes"], table[key][1]["nodes"], tick)
        created.update({(pair, local): instance for local, instance in names.items()})
        net = reduce_pair(net, symbols, table, pair, tick)
        states.append(net)
    return states, created


def wiring_under(net, names):
    def rename(p):
        if p.startswith("@"):
            return p
        name, slot = p.split(".")
        return names[name] + "." + slot
    return normal_wires([[rename(p), rename(q)] for p, q in net["wires"]])


def check_witness(left, right, names, survivors):
    """Check every cell and every numbered port without canonical codes or hashing."""
    insist(isinstance(names, dict) and set(names) == set(left["nodes"]),
           "witness must cover all source nodes")
    insist(all(isinstance(n, str) for n in names.values())
           and sorted(names.values()) == sorted(right["nodes"]), "witness is not a bijection")
    insist(all(names.get(n) == n for n in survivors), "witness moved an untouched node")
    insist(all(left["nodes"][a] == right["nodes"][b] for a,b in names.items()),
           "witness changed a node symbol")
    insist(left["free"] == right["free"] and left["loops"] == right["loops"],
           "free interface or closed-wire multiplicity differs")
    insist(wiring_under(left, names) == right["wires"], "witness does not preserve ordered ports")


def diamond(book, raw, requested=None):
    symbols, table = rulebook(book)
    net = normal_net(raw, symbols)
    available = pairs(net, table)[0]
    if requested is None:
        chosen = available[:2]
    else:
        insist(isinstance(requested, list) and len(requested) == 2 and
               all(isinstance(p, list) and len(p) == 2 and
                   all(isinstance(n,str) for n in p) for p in requested),
               "provide exactly two pairs, each with two node ids")
        chosen = [tuple(sorted(p)) for p in requested]
    report = dict(format="port-duet/diamond-1", book=book, initial=net,
                  available=[list(p) for p in available], pairs=[list(p) for p in chosen])
    if len(chosen) != 2 or len(set(chosen)) < 2 or any(p not in available for p in chosen):
        return dict(report, status="inapplicable", reason="need two distinct initially enabled pairs")
    legs = []
    origins = []
    for order in (chosen, list(reversed(chosen))):
        states, names = leg(net, symbols, table, order)
        legs.append(dict(order=[list(p) for p in order], states=states))
        origins.append(names)
    report["branches"] = legs
    if any(len(branch["states"]) != 2 for branch in legs):
        return dict(report, status="counterexample", reason="one initial pair ceased to be enabled")
    left, right = [branch["states"][-1] for branch in legs]
    if component_codes(left, symbols) != component_codes(right, symbols):
        return dict(report, status="counterexample", reason="the two residual graphs differ")
    # Survivors retain their ids; equal local RHS names have the same creation event.
    survivors = set(net["nodes"]).difference(*chosen)
    mapping = {name:name for name in sorted(survivors)}
    mapping.update({left_id:origins[1][origin] for origin,left_id in origins[0].items()})
    check_witness(left, right, mapping, survivors)
    return dict(report, status="certified", bijection=mapping)


def verify_diamond(report):
    insist(isinstance(report, dict), "expected a diamond certificate")
    fields(report, ("format","book","initial","available","pairs","status","branches","bijection"))
    insist(report["format"] == "port-duet/diamond-1" and report["status"] == "certified",
           "expected a certified local diamond")
    recomputed = diamond(report["book"], report["initial"], report["pairs"])
    insist(recomputed["status"] == "certified", "claimed square is inapplicable or does not commute")
    # Different valid bijections may witness the same two recomputed end states.
    for k in ("initial","pairs","available","branches"):
        insist(digest(recomputed[k]) == digest(report[k]), f"certificate differs at {k}")
    left, right = [branch["states"][-1] for branch in recomputed["branches"]]
    survivors = set(report["initial"]["nodes"]).difference(*report["pairs"])
    check_witness(left, right, report["bijection"], survivors)
    return report


def describe_diamond(report):
    print(report["status"])
    if report["status"] != "certified":
        print(report["reason"])
        print("enabled:", report["available"])
        return
    for branch in report["branches"]:
        print("  " + "  then  ".join(" × ".join(p) for p in branch["order"]))
    end = report["branches"][0]["states"][-1]
    print(f'  {len(report["bijection"])} node matches, {len(end["wires"])} checked wires, '
          f'{len(end["free"])} fixed boundary ports, {end["loops"]} closed wires')
