"""Expression trees, depth-first scheduling and a bounded-register evaluator."""
import ast
import operator
from dataclasses import dataclass
from functools import cache

MASK = (1 << 32) - 1
ARITHMETIC = {"ADD": operator.add, "SUB": operator.sub, "MUL": operator.mul}
SYMBOL = {"ADD": "+", "SUB": "-", "MUL": "*"}


@dataclass(eq=False, frozen=True)
class Tree:
    op: str
    value: int = 0
    left: "Tree | None" = None
    right: "Tree | None" = None


def parse(source):
    if len(source) > 4096:
        raise ValueError("expression exceeds 4096 characters")
    ops = {ast.Add: "ADD", ast.Sub: "SUB", ast.Mult: "MUL"}
    try:
        root = ast.parse(source.strip(), mode="eval").body
    except (SyntaxError, RecursionError, ValueError) as exc:
        raise ValueError("invalid expression syntax") from exc
    if sum(isinstance(node, ast.Constant) for node in ast.walk(root)) > 128:
        raise ValueError("maximum 128 leaves")

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return Tree("CONST", node.value & MASK)
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            return Tree(ops[type(node.op)], left=visit(node.left), right=visit(node.right))
        raise ValueError("use integer literals, parentheses and binary + - *")

    return visit(root)


def notation(tree):
    if tree.op == "CONST":
        return str(tree.value)
    return f"({notation(tree.left)} {SYMBOL[tree.op]} {notation(tree.right)})"


def reference(tree):
    if tree.op == "CONST":
        return tree.value
    left, right = reference(tree.left), reference(tree.right)
    if tree.op == "ADD":
        return (left + right) & MASK
    if tree.op == "SUB":
        return (left - right) & MASK
    return (left * right) & MASK


def register_needs(tree):
    result = {}

    def visit(node):
        if node.op == "CONST":
            count = 1
        else:
            a, b = visit(node.left), visit(node.right)
            count = max(a, b) + int(a == b)
        result[node] = count
        return count

    visit(tree)
    return result


def compile_tree(tree, budget, order):
    if not 2 <= budget <= 32:
        raise ValueError("register budget must be in 2..32")
    if order not in ("ltr", "su"):
        raise ValueError("unknown schedule")
    need = register_needs(tree)
    children = {}
    for node in need:
        if node.op != "CONST":
            reverse = order == "su" and need[node.right] > need[node.left]
            children[node] = (node.right, node.left) if reverse else (node.left, node.right)

    @cache
    def plan(node, available):
        if node.op == "CONST":
            return 0, False
        if available < 2:
            return float("inf"), False
        first, second = children[node]
        # The first result either occupies one register or costs a PUSH/POP pair.
        held = plan(second, available - 1)[0]
        spilled = 2 + plan(second, available)[0]
        return plan(first, available)[0] + min(held, spilled), spilled < held

    code = []

    def emit(node, free):
        if node.op == "CONST":
            code.append(("CONST", free[0], node.value))
            return free[0]
        first, second = children[node]
        first_reg = emit(first, free)
        if plan(node, len(free))[1]:
            code.append(("PUSH", first_reg))
            second_reg = emit(second, free)
            first_reg = next(reg for reg in free if reg != second_reg)
            code.append(("POP", first_reg))
        else:
            second_reg = emit(second, tuple(reg for reg in free if reg != first_reg))
        left, right = (first_reg, second_reg) if first is node.left else (second_reg, first_reg)
        code.append((node.op, left, left, right))
        return left

    result = emit(tree, tuple(range(budget)))
    predicted = plan(tree, budget)[0]
    plan.cache_clear()
    return code, result, predicted


def execute(code, result, budget):
    registers = [None] * budget
    stack = []
    peak = pushes = pops = 0

    def read(index):
        if not 0 <= index < budget or registers[index] is None:
            raise ValueError("invalid register read")
        return registers[index]

    for op, reg, *args in code:
        if not 0 <= reg < budget:
            raise ValueError("invalid destination register")
        if op == "CONST":
            registers[reg] = args[0] & MASK
        elif op == "PUSH":
            stack.append(read(reg))
            registers[reg] = None
            pushes += 1
            peak = max(peak, len(stack))
        elif op == "POP":
            if not stack:
                raise ValueError("spill stack underflow")
            registers[reg] = stack.pop()
            pops += 1
        elif op in ARITHMETIC:
            registers[reg] = ARITHMETIC[op](read(args[0]), read(args[1])) & MASK
        else:
            raise ValueError("unknown instruction")
    if stack:
        raise ValueError("unbalanced spill stack")
    return {"value": read(result), "stores": pushes, "reloads": pops,
            "accesses": pushes + pops, "peak_slots": peak, "instructions": len(code)}


def checked_run(tree, budget, order):
    code, result, predicted = compile_tree(tree, budget, order)
    actual = execute(code, result, budget)
    if actual["value"] != reference(tree) or actual["accesses"] != predicted:
        raise ValueError("emitted program disagrees with interpreter or cost planner")
    return code, actual


def assembly(instruction):
    op, reg, *args = instruction
    if op == "CONST":
        return f"CONST r{reg}, {args[0]}"
    return f"{op:5} " + ", ".join(f"r{x}" for x in (reg, *args))
