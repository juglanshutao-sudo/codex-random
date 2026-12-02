"""Independent exhaustive simple-path oracle for small CFGs; not BFS.

Enumerate graph prefixes without semantic pruning, then filter complete paths
by use-before-definition. A minimum-edge path cannot need a repeated node.
"""
import random

from borrow_lens.explanations import shortest_future_use
from borrow_lens.model import parse


def simple_prefixes(program, start):
    pending = [(start,)]
    while pending:
        prefix = pending.pop()
        yield prefix
        pending.extend(prefix + (successor,) for successor in program.successors[prefix[-1]]
                       if successor not in prefix)


def legal_use_path(program, path, reference):
    instructions = [program.instructions[n] for n in path]
    final = instructions[-1]
    if final.op not in ("use", "write", "drop") or final.args[0] != reference:
        return False
    for instruction in instructions[:-1]:
        if instruction.op == "borrow" and instruction.args[0] == reference:
            return False
        if instruction.op in ("use", "write", "drop") and instruction.args[0] == reference:
            return False  # the first use ends this explanation, including drop
    return True


def audit_generated(count=96, seed=2026120211):
    rng = random.Random(seed)
    statements = ["use r", "write r", "drop r", "borrow r = &x", "borrow s = &y",
                  "use s", "drop s", "new x", "drop x"]
    stats = {"seed": seed, "graphs": count, "queries": 0, "simple_prefixes_enumerated": 0,
             "positive_queries": 0, "negative_queries": 0, "longest_shortest_path_edges": 0,
             "oracle": "exhaustive simple graph prefixes, independently filtered for first use before rebind"}
    targets = ["b0", "b1", "b2", "b3", "done"]
    for case in range(count):
        source = "owner x\nowner y\nref r\nref s\ninput gate\nentry b0\n"
        for block in range(4):
            source += (f"b{block}:\n{rng.choice(statements)}\nbranch gate ? "
                       f"{rng.choice(targets)} : {rng.choice(targets)}\n")
        source += f"done:\n{rng.choice(statements)}\nreturn\n"
        program = parse(source, f"oracle-{case}.own")
        for start in range(len(program.instructions)):
            prefixes = list(simple_prefixes(program, start))
            stats["simple_prefixes_enumerated"] += len(prefixes)
            for reference in ("r", "s"):
                stats["queries"] += 1
                legal = [path for path in prefixes if legal_use_path(program, path, reference)]
                actual = shortest_future_use(program, start, reference)
                context = (case, start, reference, source)
                if not legal:
                    if actual is not None:
                        raise AssertionError(("invented a path", actual, context))
                    stats["negative_queries"] += 1
                else:
                    minimum = min(len(path) for path in legal)
                    if actual is None or tuple(actual) not in legal or len(actual) != minimum:
                        raise AssertionError(("invalid or nonminimal path", actual, minimum, context))
                    stats["positive_queries"] += 1
                    stats["longest_shortest_path_edges"] = max(stats["longest_shortest_path_edges"], minimum - 1)
    return stats
