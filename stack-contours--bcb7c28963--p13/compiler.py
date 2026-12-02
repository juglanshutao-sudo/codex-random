"""Label each syntax occurrence, then emit two schedules iteratively."""
from language import parse

FORMAT = "stack-contours/1"


def compile_source(source):
    nodes = parse(source)
    proof = []
    for node in nodes:
        if not node.children:
            row = {"min": 1, "left": 1}
        elif len(node.children) == 1:
            child = proof[node.children[0]]
            row = {"min": child["min"], "left": child["left"]}
        else:
            a, b = (proof[i] for i in node.children)
            lr = max(a["min"], 1 + b["min"])
            rl = max(b["min"], 1 + a["min"])
            row = {"min": min(lr, rl), "left": max(a["left"], 1 + b["left"]),
                   "lr": lr, "rl": rl}
        proof.append(row)

    def emit(optimized):
        code = []
        work = [len(nodes) - 1]
        while work:
            action = work.pop()
            if isinstance(action, str):
                code.append([action])
                continue
            node = nodes[action]
            if not node.children:
                code.append([node.op, node.value])
            elif len(node.children) == 1:
                work.extend([node.op, node.children[0]])
            else:
                l, r = node.children
                row = proof[action]
                if optimized and row["rl"] < row["lr"]:
                    work.extend(["R" + node.op, l, r])
                else:
                    work.extend([node.op, r, l])
        return code

    return {"format": FORMAT, "source": source, "proof": proof,
            "left": emit(False), "optimal": emit(True)}
