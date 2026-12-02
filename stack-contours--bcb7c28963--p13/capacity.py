"""Derive budget and source-occurrence evidence from a checked witness."""


def source_label(node):
    return (node.op + " " + node.value).strip()


def node_evidence(nodes, proof, witness, index):
    """Report the actual PC interval and local peak of one syntax occurrence."""
    node = nodes[index]
    first_id = index
    while nodes[first_id].children:
        direction = -1 if witness.first[first_id] == "right" else 0
        first_id = nodes[first_id].children[direction]
    start, end = witness.end_pc[first_id], witness.end_pc[index]
    base = witness.heights[start - 1] if start else 0
    report = {"node": index, "offset": node.offset, "instruction": source_label(node),
              "children": list(node.children), "proof": proof[index],
              "child_minima": [proof[c]["min"] for c in node.children],
              "first": witness.first[index], "pc_start": start, "pc_end": end,
              "entry_slots": base, "local_peak": max(witness.heights[start:end+1]) - base}
    return report


def obstruction(nodes, proof, budget):
    """Find a smallest-by-inclusion subtree that exceeds the same budget."""
    index = len(nodes) - 1
    while True:
        next_node = next((c for c in nodes[index].children if proof[c]["min"] > budget), None)
        if next_node is None:
            break
        index = next_node
    node = nodes[index]
    result = {"node": index, "offset": node.offset, "instruction": source_label(node),
              "minimum": proof[index]["min"]}
    if node.children:
        result.update(kind="both-orders-exceed", children=list(node.children),
                      child_minima=[proof[c]["min"] for c in node.children],
                      left_first=proof[index]["lr"], right_first=proof[index]["rl"])
    else:
        result.update(kind="leaf-needs-one")
    return result


def assess(nodes, proof, witness, plan, budget):
    minimum = proof[-1]["min"]
    peak = max(witness.heights)
    report = {"plan": plan, "budget": budget, "required": peak, "fits": peak <= budget,
              "minimum": minimum, "feasible": minimum <= budget,
              "first_excess": None, "obstruction": None}
    if peak <= budget:
        return report
    at_pc = [0] * len(nodes)
    for index, pc in enumerate(witness.end_pc):
        at_pc[pc] = index
    live = []
    for pc, index in enumerate(at_pc):
        node = nodes[index]
        arity = len(node.children)
        if arity:
            del live[-arity:]
        live.append(index)
        if len(live) > budget:
            report["first_excess"] = {
                "pc": pc, "node": index, "height": len(live),
                "live_bottom_to_top": [
                    {"node": i, "offset": nodes[i].offset, "pc": witness.end_pc[i],
                     "instruction": source_label(nodes[i])} for i in live]}
            break
    if minimum > budget:
        report["obstruction"] = obstruction(nodes, proof, budget)
    return report


def describe_capacity(report):
    lines = [f"plan={report['plan']}  budget={report['budget']}  required={report['required']}  "
             f"minimum={report['minimum']}  fits={'yes' if report['fits'] else 'no'}"]
    excess = report["first_excess"]
    if excess:
        lines.append(f"first excess: pc {excess['pc']}, node {excess['node']}, height {excess['height']}")
        lines.append("live values, bottom to top:")
        for v in excess["live_bottom_to_top"]:
            lines.append(f"  node {v['node']} at offset {v['offset']}, pc {v['pc']}: {v['instruction']}")
    block = report["obstruction"]
    if block:
        lines.append(f"every legal schedule exceeds the budget at subtree {block['node']} "
                     f"({block['instruction']} at offset {block['offset']})")
        if block["kind"] == "leaf-needs-one":
            lines.append("  a leaf needs 1 slot")
        else:
            lines.append(f"  children {block['children']} require {block['child_minima']}; "
                         f"left-first={block['left_first']}, right-first={block['right_first']}")
    elif excess:
        lines.append(f"optimal witness fits with {report['minimum']} slots")
    return "\n".join(lines)
