"""Build a sufficient eventual-period certificate and a deterministic fallback probe set."""
from math import lcm
from plural_rule import COMPARISONS, MAX_N

CERTIFICATE_BUDGET = 4096


def periodicity(node):
    """(cutover, period): f(n) == f(n+period) for n >= cutover, within uint64."""
    op, args = node.op, node.args
    if op == "const":
        return 0, 1
    if op == "n":
        return None
    if op == "%" and args[0].op == "n" and args[1].op == "const":
        divisor = args[1].args[0]
        return (0, divisor or 1)  # n % 0 fails identically at every input.
    if op in COMPARISONS and {args[0].op, args[1].op} == {"n", "const"}:
        constant = next(a.args[0] for a in args if a.op == "const")
        return constant + 1, 1
    children = [periodicity(child) for child in args]
    if any(c is None for c in children):
        return None
    return max(c[0] for c in children), lcm(*(c[1] for c in children))


def boundaries(tree):
    """Probe constants and wraparound; align obvious modular residues to guard thresholds."""
    constants = {0, 1, MAX_N}
    congruences = []

    def walk(node):
        if node.op == "const":
            constants.add(node.args[0])
            return
        if node.op in COMPARISONS:
            for mod, residue in (node.args, node.args[::-1]):
                if mod.op == "%" and residue.op == "const":
                    variable, divisor = mod.args
                    if variable.op == "n" and divisor.op == "const" and divisor.args[0]:
                        congruences.append((divisor.args[0], residue.args[0]))
        for child in node.args:
            walk(child)

    walk(tree)
    centers = set(constants)
    for modulus, residue in congruences:
        if residue >= modulus:
            continue
        for threshold in constants:
            aligned = threshold - (threshold - residue) % modulus
            centers.update((aligned, aligned + modulus))
    return {value + offset for value in centers for offset in (-1, 0, 1) if 0 <= value + offset <= MAX_N}


def plan(tree, scan, at):
    probes = set(range(scan + 1)) | at | boundaries(tree)
    certificate = periodicity(tree)
    meta = {"mode": "sampled", "prefix_end": scan, "domain": "uint64"}
    if certificate:
        cutover, period = certificate
        required = cutover + period
        if required <= CERTIFICATE_BUDGET:
            probes.update(range(required))
            meta.update(mode="exact-periodic", cutover=cutover, period=period, representative_counts=required)
        else:
            meta["reason"] = f"certificate needs {required} representatives; budget is {CERTIFICATE_BUDGET}"
    else:
        meta["reason"] = "no supported periodicity certificate for this syntax"
    meta["tested"] = len(probes)
    return sorted(probes), meta
