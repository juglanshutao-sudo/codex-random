"""Two execution engines. Only the input contract and output schema are shared."""
import operator

from ir import Diagnostic, require


def execution_inputs(p, args, fuel):
    require(len(args) == len(p["params"]), f"expected {len(p['params'])} integer arguments, got {len(args)}")
    require(all(type(a) is int for a in args), "arguments must be integers")
    require(type(fuel) is int and fuel > 0, "fuel must be a positive block-visit count")


def fuel_exhausted(engine, fuel, path, next_block):
    recent = " -> ".join(path[-6:] + [next_block])
    return Diagnostic(f"{engine} execution exhausted fuel={fuel} before visiting {next_block}; "
                      f"recent path (including next): {recent}; rerun with a larger --fuel to extend the trace")


def mutable_run(p, args, fuel):
    execution_inputs(p, args, fuel)
    frame = dict(zip(p["params"], args))
    path = []
    pc = p["entry"]
    for _ in range(fuel):
        path.append(pc)
        code = p["blocks"][pc]
        for dest, op, *operands in code["code"]:
            vs = [frame[a] if isinstance(a, str) else a for a in operands]
            if op == "mov":
                val = vs[0]
            elif op == "add":
                val = vs[0] + vs[1]
            elif op == "sub":
                val = vs[0] - vs[1]
            elif op == "mul":
                val = vs[0] * vs[1]
            elif op == "lt":
                val = int(vs[0] < vs[1])
            elif op == "eq":
                val = int(vs[0] == vs[1])
            else:
                raise Diagnostic(f"{pc}: unknown operation {op}")
            frame[dest] = val
        op, arg, *targets = code["term"]
        if op == "jmp":
            pc = arg
            continue
        x = frame[arg] if isinstance(arg, str) else arg
        if op == "ret":
            return x, path
        pc = targets[0] if x else targets[1]
    raise fuel_exhausted("mutable", fuel, path, pc)


SSA_OPS = {"mov": lambda x: x, "add": operator.add, "sub": operator.sub, "mul": operator.mul,
           "eq": operator.eq, "lt": operator.lt}


def ssa_run(p, args, fuel, trace=None):
    execution_inputs(p, args, fuel)
    registers = dict(zip(p["params"], args))
    path = []
    previous, current = None, p["entry"]

    def operand(x):
        return x if type(x) is int else registers[x]

    while len(path) < fuel:
        block = p["blocks"][current]
        path.append(current)
        selected = {dest: incoming[previous] for dest, incoming in block["phi"].items()}
        updates = {dest: operand(source) for dest, source in selected.items()}
        registers.update(updates)
        if trace is not None and selected:
            trace.append({"visit": len(path), "edge": [previous, current],
                          "phis": {dest: [src, updates[dest]] for dest, src in selected.items()}})
        for dest, op, *args in block["code"]:
            registers[dest] = int(SSA_OPS[op](*(operand(a) for a in args)))
        term = block["term"]
        if term[0] == "ret":
            return operand(term[1]), path
        previous = current
        if term[0] == "br":
            current = term[2 + int(operand(term[1]) == 0)]
        else:
            current = term[1]
    raise fuel_exhausted("SSA", fuel, path, current)
