"""Translation validation with symbolic SSA names in physical storage."""
from ir import Invalid, parse
from machine import check


def verify(package):
    keys = {"format", "source", "homes", "groups", "target"}
    if type(package) is not dict or set(package) != keys or package["format"] != "spillway/1":
        raise Invalid("invalid bundle header")
    block = parse(package["source"])
    target, homes, groups = (package[k] for k in ("target", "homes", "groups"))
    check(target)
    code = target["code"]
    if (type(groups) is not list or len(groups) != len(block)
            or any(type(n) is not int or n < 1 for n in groups) or sum(groups) != len(code)):
        raise Invalid("source groups do not cover code")
    if type(homes) is not dict or set(homes) != {s.name for s in block if s.name}:
        raise Invalid("home names differ from definitions")
    # Compute last uses independently, backwards from the return.
    last, occupants = {}, {}
    for i in reversed(range(len(block))):
        s = block[i]
        for val in s.uses():
            last.setdefault(val, i)
        if not s.name:
            continue
        entry = homes[s.name]
        if type(entry) is not list or len(entry) != 4:
            raise Invalid(f"invalid home for {s.name}")
        start, end, kind, loc = entry
        expected_end = 2 * last[s.name] + 1 if s.name in last else 2*i + 2
        if (type(start) is not int or type(end) is not int or start != 2*i + 1
                or end != expected_end):
            raise Invalid(f"wrong interval for {s.name}")
        if (type(loc) is not int or kind not in ("reg", "slot") or loc < 0
                or loc >= (target["registers"] - 2 if kind == "reg" else target["slots"])):
            raise Invalid(f"invalid permanent home for {s.name}")
        occupant = occupants.get((kind, loc))
        if occupant is not None and end > occupant[0]:
            raise Invalid(f"{s.name} overlaps {occupant[1]} in {kind}{loc}")
        occupants[kind, loc] = (start, s.name)
    reg = [None] * target["registers"]
    slot = [None] * target["slots"]
    offset = 0
    owners = {}
    for i, (s, n) in enumerate(zip(block, groups)):
        core = 0
        changed = set()
        for pc in range(offset, offset+n):
            op, *a = code[pc]
            err = f"pc {pc}, source line {s.line}: "
            if op in ("LD", "ST"):
                dst, src = a
                storage, old = (reg, slot) if op == "LD" else (slot, reg)
                if old[src] is None:
                    raise Invalid(err + f"{op} reads undefined storage")
                storage[dst] = old[src]
                changed.add(("reg" if op == "LD" else "slot", dst))
                continue
            core += 1
            expected = "IMM" if s.op == "const" else s.op.upper()
            if core != 1 or op != expected or a[0] != s.bits:
                raise Invalid(err + f"expected one {expected}.i{s.bits}")
            if op in ("IMM", "ARG"):
                if a[2] != s.args[0]:
                    raise Invalid(err + "incorrect literal or argument")
            else:
                sources = a[1:] if op == "RET" else a[2:]
                actual = tuple(reg[r] for r in sources)
                if actual != s.args:
                    raise Invalid(err + f"expected operands {s.args}, found {actual}")
            if s.name:
                reg[a[1]] = s.name
                changed.add(("reg", a[1]))
        if core != 1:
            raise Invalid(f"source line {s.line} lacks its instruction")
        if s.name:
            _, end, kind, loc = homes[s.name]
            owners[kind, loc] = (s.name, end)
            changed.add((kind, loc))
        # At a boundary, only writes and a newly assigned home can invalidate
        # the preceding boundary's proof. Expiration is checked lazily.
        point = 2*i + 1
        for kind, loc in changed:
            owner = owners.get((kind, loc))
            if owner is None or owner[1] <= point:
                continue
            actual = (reg if kind == "reg" else slot)[loc]
            if actual != owner[0]:
                raise Invalid(f"pc {offset+n-1}, source line {s.line}: "
                              f"live {owner[0]} assigned to {kind}{loc}, found {actual}")
        offset += n
    return block
