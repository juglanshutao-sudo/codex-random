"""Fault Choir: combinational single-stem fault diagnosis with replayable patterns."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations, islice, product
import json
from pathlib import Path
import re
import sys


MAX_INPUTS = 16
MAX_OUTPUTS = 8
MAX_NETS = 64
MAX_PATTERNS = 1024
NAME = r"[A-Za-z0-9_]+"
OPERATIONS = {"BUF", "NOT", "AND", "OR", "XOR", "NAND", "NOR", "XNOR"}


class DataError(ValueError):
    pass


@dataclass
class Circuit:
    inputs: list
    outputs: list
    gates: list  # topological triples (name, operation, args)
    nets: list   # declaration order, used only to number hypotheses

    @property
    def hypotheses(self):
        return ["healthy"] + [f"{net}/{v}" for net in self.nets for v in (0, 1)]


def parse_circuit(source):
    inputs, outputs, gates, nets = [], [], {}, []
    for line_num, raw in enumerate(source.splitlines(), 1):
        line = raw.partition("#")[0].strip()
        if not line:
            continue
        port = re.fullmatch(rf"(INPUT|OUTPUT)\s*\(\s*({NAME})\s*\)", line)
        gate = re.fullmatch(rf"({NAME})\s*=\s*([A-Z]+)\s*\(([^()]*)\)", line)
        if port:
            kind, name = port.groups()
            if kind == "OUTPUT":
                if name in outputs:
                    raise DataError(f"line {line_num}: repeated output {name}")
                outputs.append(name)
                if len(outputs) > MAX_OUTPUTS:
                    raise DataError(f"at most {MAX_OUTPUTS} outputs allowed")
                continue
            inputs.append(name)
            if len(inputs) > MAX_INPUTS:
                raise DataError(f"at most {MAX_INPUTS} inputs allowed")
        elif gate:
            name, op, operands = gate.groups()
            args = [v.strip() for v in operands.split(",")]
            if op not in OPERATIONS or any(not re.fullmatch(NAME, a) for a in args):
                raise DataError(f"line {line_num}: unsupported gate or invalid operand")
            if op in ("NOT", "BUF") and len(args) != 1:
                raise DataError(f"line {line_num}: {op} takes one operand")
            if op not in ("NOT", "BUF") and not 2 <= len(args) <= 16:
                raise DataError(f"line {line_num}: {op} takes 2 to 16 operands")
            gates[name] = (op, args)
        else:
            raise DataError(f"line {line_num}: expected port or gate assignment")
        if name in nets:
            raise DataError(f"line {line_num}: multiple drivers for {name}")
        nets.append(name)
        if len(nets) > MAX_NETS:
            raise DataError(f"at most {MAX_NETS} driven nets allowed")
    if not inputs or not outputs:
        raise DataError("at least one input and one output required")
    done = set(inputs)
    ordered, active = [], set()

    def visit(net):
        if net in done:
            return
        if net not in gates:
            raise DataError(f"undriven net {net}")
        if net in active:
            raise DataError(f"combinational cycle at {net}")
        active.add(net)
        op, args = gates[net]
        for dependency in args:
            visit(dependency)
        ordered.append((net, op, args))
        active.remove(net)
        done.add(net)

    for net in [*gates, *outputs]:
        visit(net)
    return Circuit(inputs, outputs, ordered, nets)


def patterns(source, width):
    seen = {}
    for line_num, line in enumerate(source.splitlines(), 1):
        bits = line.partition("#")[0].strip()
        if not bits:
            continue
        if len(bits) != width or any(b not in "01" for b in bits):
            raise DataError(f"pattern line {line_num}: expected exactly {width} binary digits")
        seen[bits] = None
        if len(seen) > MAX_PATTERNS:
            raise DataError(f"at most {MAX_PATTERNS} distinct supplied patterns")
    return list(seen)


class Simulator:
    """One integer lane per hypothesis. Force each net only after its driver runs."""
    def __init__(self, circuit):
        self.circuit = circuit
        self.count = 1 + 2 * len(circuit.nets)
        self.mask = (1 << self.count) - 1
        self.sa0 = {net: 1 << (1 + 2*i) for i, net in enumerate(circuit.nets)}

    def inject(self, net, word):
        zero_lane = self.sa0[net]
        return (word & ~zero_lane) | (zero_lane << 1)

    def responses(self, bits):
        circuit = self.circuit
        values = {net: self.inject(net, self.mask if bit == "1" else 0)
                  for net, bit in zip(circuit.inputs, bits)}
        for net, op, args in circuit.gates:
            word = values[args[0]]
            for arg in args[1:]:
                if op in ("AND", "NAND"):
                    word &= values[arg]
                elif op in ("OR", "NOR"):
                    word |= values[arg]
                else:
                    word ^= values[arg]
            if op in ("NOT", "XNOR", "NAND", "NOR"):
                word ^= self.mask
            values[net] = self.inject(net, word)
        responses = bytearray(self.count)
        for out in circuit.outputs:
            word = values[out]
            for lane in range(self.count):
                responses[lane] = (responses[lane] << 1) | ((word >> lane) & 1)
        return bytes(responses)


def refine(groups, row):
    refined = []
    for group in groups:
        by_response = defaultdict(list)
        for i in group:
            by_response[row[i]].append(i)
        refined.extend(by_response.values())
    return refined


def ambiguity(groups):
    return sum(len(g) * (len(g) - 1) // 2 for g in groups)


def select_batch(initial, candidates, rows):
    """Cover every tied pair separable in the explored pool.

    For a pair i>j, bit (i * count + j) names it uniquely. Each candidate
    covers pairs that begin in one observed class but produce unequal words.
    """
    count = sum(map(len, initial))
    tied_predecessors = [0] * count
    for group in initial:
        seen = 0
        for i in sorted(group):
            tied_predecessors[i] = seen
            seen |= 1 << i

    coverage = {}
    for vector in candidates:
        row = rows[vector]
        matching = defaultdict(int)
        for i, response in enumerate(row):
            matching[response] |= 1 << i
        covered = 0
        for i, response in enumerate(row):
            differing = tied_predecessors[i] & ~matching[response]
            covered |= differing << (i * count)
        if covered and covered not in coverage:
            coverage[covered] = vector

    goal = 0
    for mask in coverage:
        goal |= mask
    remaining = goal
    chosen = []
    while remaining:
        best = max(coverage, key=lambda m: (m & remaining).bit_count())
        chosen.append(best)
        remaining &= ~best

    # Try dropping early greedy choices made redundant by later ones.
    for mask in reversed(chosen.copy()):
        rest = [m for m in chosen if m != mask]
        if union(rest) == goal:
            chosen = rest

    exact_size = len(coverage) <= 16
    if exact_size:
        for size in range(1, len(chosen)):
            smaller = next((s for s in combinations(coverage, size) if union(s) == goal), None)
            if smaller is not None:
                chosen = list(smaller)
                break

    added = [coverage[m] for m in chosen]
    final = initial
    for v in added:
        final = refine(final, rows[v])
    return added, final, {
        "distinct_nonempty_pair_masks": len(coverage),
        "minimum_additions_proven_in_pool": exact_size
    }


def union(masks):
    total = 0
    for mask in masks:
        total |= mask
    return total


def search_order(width, budget):
    """Give each input both polarities early when a full sweep is out of reach."""
    if budget >= 2**width:
        yield from ("".join(v) for v in product("01", repeat=width))
        return
    maximum = 2**width - 1
    priority = [0, maximum]
    for bit in range(width):
        one = 1 << bit
        priority.extend([one, maximum ^ one])
    early = set(priority)
    for value in dict.fromkeys(priority):
        yield format(value, f"0{width}b")
    # Odd-step modular traversal permutes all 2**width assignments.
    for i in range(2**width):
        value = (i * 40503) & maximum
        if value not in early:
            yield format(value, f"0{width}b")


def analyze(circuit, supplied, budget=256, pair=None):
    if not 0 <= budget <= MAX_PATTERNS:
        raise DataError(f"search budget must be 0 to {MAX_PATTERNS}")
    hypotheses = circuit.hypotheses
    if pair and (pair[0] == pair[1] or any(x not in hypotheses for x in pair)):
        raise DataError("pair requires two different labels: healthy or NET/0 or NET/1")
    width = len(circuit.inputs)
    seed_set = set(supplied)
    universe = search_order(width, budget)
    candidates = list(islice((v for v in universe if v not in seed_set),
                             max(0, budget - len(supplied))))
    explored = supplied + candidates
    simulator = Simulator(circuit)
    rows = {v: simulator.responses(v) for v in explored}
    exact = len(rows) == 2**width
    initial = [list(range(len(hypotheses)))]
    for v in supplied:
        initial = refine(initial, rows[v])
    additions, final, compaction = select_batch(initial, candidates, rows)
    batch = supplied + additions
    output_width = len(circuit.outputs)
    matrix = {}
    for i, fault in enumerate(hypotheses):
        matrix[fault] = {
            "outputs": [format(rows[v][i], f"0{output_width}b") for v in batch],
            "detection": "".join("1" if rows[v][i] != rows[v][0] else "0" for v in batch)
        }
    result = {
        "input_order": circuit.inputs, "output_order": circuit.outputs,
        "supplied": supplied, "additional": additions, "batch": batch,
        "search": {"tested": len(rows), "domain": 2**width, "exhaustive": exact},
        "compaction": compaction,
        "initial_classes": [[hypotheses[i] for i in group] for group in initial],
        "final_classes": [[hypotheses[i] for i in group] for group in final],
        "initial_tied_pairs": ambiguity(initial), "final_tied_pairs": ambiguity(final),
        "final_ties": "equivalent" if exact else "unresolved",
        "matrix": matrix
    }
    if pair:
        left, right = pair
        for k, vector in enumerate(batch):
            a = matrix[left]["outputs"][k]
            b = matrix[right]["outputs"][k]
            if a != b:
                result["pair"] = {"labels": list(pair), "status": "distinguished",
                                  "vector": vector, "responses": [a, b]}
                break
        else:
            result["pair"] = {"labels": list(pair), "status": result["final_ties"]}
    return result


def display(report):
    search = report["search"]
    print("Inputs ", " ".join(report["input_order"]))
    print("Outputs", " ".join(report["output_order"]))
    print("Supplied vectors:", " ".join(report["supplied"]) or "(empty)")
    print("Initial classes (matching supplied responses):")
    for group in report["initial_classes"]:
        print(" ", " ".join(group))
    print("Additional vectors:", " ".join(report["additional"]) or "(none)")
    print("Minimum additions proven in explored pool:",
          report["compaction"]["minimum_additions_proven_in_pool"])
    print(f"Explored {search['tested']}/{search['domain']} assignments.")
    print(f"Tied pairs: {report['initial_tied_pairs']} -> {report['final_tied_pairs']}.")
    print(f"Final classes (remaining ties: {report['final_ties']}):")
    for group in report["final_classes"]:
        print(" ", " ".join(group))
    print("Output words and detection bits, in supplied + additional order:")
    for label, row in report["matrix"].items():
        print(f"  {label:12} {' '.join(row['outputs'])} | {row['detection']}")
    if "pair" in report:
        print("Pair:", json.dumps(report["pair"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("circuit", type=Path)
    parser.add_argument("vectors", type=Path, help="one binary input word per line")
    parser.add_argument("--budget", type=int, default=256,
                        help="target total distinct assignments, always includes all supplied")
    parser.add_argument("--pair", nargs=2, metavar=("LEFT", "RIGHT"))
    parser.add_argument("--format", choices=("text", "json", "vectors"), default="text")
    args = parser.parse_args(argv)
    try:
        circuit = parse_circuit(args.circuit.read_text(encoding="utf-8"))
        supplied = patterns(args.vectors.read_text(encoding="utf-8"), len(circuit.inputs))
        result = analyze(circuit, supplied, args.budget, args.pair)
    except (DataError, OSError, UnicodeError) as error:
        parser.exit(2, f"fault choir: {error}\n")
    if args.format == "json":
        print(json.dumps(result, indent=2))
    elif args.format == "vectors":
        for vector in result["batch"]:
            print(vector)
    else:
        display(result)


if __name__ == "__main__":
    main()
