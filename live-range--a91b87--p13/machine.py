"""Lower into a machine with persistent registers, stack slots and two scratch lanes."""
import operator

BINARY = {"add": operator.add, "sub": operator.sub, "mul": operator.mul,
          "lt": lambda x, y: int(x < y), "eq": lambda x, y: int(x == y)}


def lower(blocks, homes):
    machine = {}
    for b, code in blocks.items():
        groups = []
        for inst in code:
            ops, loaded, operands = [], {}, []
            for v in inst.uses:
                home = homes[v]
                if home.startswith("s") and v not in loaded:
                    loaded[v] = f"t{len(loaded)}"
                    ops.append(["load", loaded[v], home])
                operands.append(loaded.get(v, home))
            if inst.dest:
                dest = homes[inst.dest]
                spilled = dest.startswith("s")
                physical = "t0" if spilled else dest
                inputs = list(inst.args) if inst.op in {"arg", "const"} else operands
                ops.append([inst.op, physical, *inputs])
                if spilled:
                    ops.append(["store", dest, physical])
            else:
                ops.append([inst.op, *operands, *inst.targets])
            groups.append(ops)
        machine[b] = groups
    return machine


def execute(blocks, program, arguments, limit, visits=None):
    """Control-flow budget is measured in source-level instructions on both machines."""
    if limit < 1:
        raise ValueError("step limit must be positive")
    state = {}
    block, index = next(iter(blocks)), 0
    traffic = {"load": 0, "store": 0}
    for step in range(1, limit + 1):
        if visits is not None:
            visits[block, index] += 1
        group = program[block][index]
        index += 1
        for op, *args in group:
            if op == "jmp":
                block, index = args[0], 0
            elif op == "br":
                block, index = args[1] if state[args[0]] else args[2], 0
            elif op == "ret":
                return {"value": state[args[0]], "steps": step, **traffic}
            elif op == "arg":
                idx = int(args[1])
                if idx >= len(arguments):
                    raise ValueError(f"missing argument {idx}")
                state[args[0]] = arguments[idx]
            elif op == "const":
                state[args[0]] = int(args[1])
            elif op in {"load", "store", "copy"}:
                state[args[0]] = state[args[1]]
                if op != "copy":
                    traffic[op] += 1
            else:
                state[args[0]] = BINARY[op](state[args[1]], state[args[2]])
    raise ValueError(f"execution reached {limit} source instructions")


def source_machine(blocks):
    return {b: [[[i.op, *([i.dest] if i.dest else []), *i.args]] for i in code]
            for b, code in blocks.items()}
