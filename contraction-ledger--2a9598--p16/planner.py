"""在无切片的二叉收缩树中精确优化乘加数，然后最小化非最终中间峰值。"""
from dataclasses import dataclass
from math import prod


MAX_EXACT_OPERANDS = 10


@dataclass(frozen=True)
class Plan:
    operations: int
    peak: int
    tree: object


def search(labels, output, dims, intermediate_cap, enumeration_limit):
    """每个子集记录最优树；叶节点保留原始具名轴，不预做一元归约。"""
    full = (1 << len(labels)) - 1
    members = [set() for _ in range(full + 1)]
    boundary = [set() for _ in range(full + 1)]
    plans = {}
    for mask in range(1, full + 1):
        bit = mask & -mask
        index = bit.bit_length() - 1
        members[mask] = members[mask ^ bit] | set(labels[index])
        if mask == bit:
            plans[mask] = Plan(0, 0, index)

    def size(axes):
        return prod(dims[a] for a in axes)

    for mask in range(1, full + 1):
        if mask in plans:
            boundary[mask] = members[mask]
        else:
            boundary[mask] = members[mask] & (set(output) | members[full ^ mask])
    candidates = 0
    if full == 1:
        keep = size(output)
        group = size(members[1] - set(output))
        plans[1] = Plan(keep * max(0, group - 1), 0, 0)

    for mask in range(1, full + 1):
        if mask in plans:
            continue
        elements = size(boundary[mask])
        own_peak = 0 if mask == full else elements
        if elements > enumeration_limit or (intermediate_cap is not None and own_peak > intermediate_cap):
            continue
        # Anchor the lowest numbered operand in the left child; each unordered split appears once.
        anchor = mask & -mask
        submask = (mask - 1) & mask
        while submask:
            other = mask ^ submask
            if submask & anchor and submask in plans and other in plans:
                candidates += 1
                reduced = (boundary[submask] | boundary[other]) - boundary[mask]
                group = size(reduced)
                multiplies = elements * group
                if multiplies <= enumeration_limit:
                    left, right = plans[submask], plans[other]
                    cost = left.operations + right.operations + multiplies + elements * max(0, group - 1)
                    peak = max(own_peak, left.peak, right.peak)
                    best = plans.get(mask)
                    if best is None or (cost, peak) < (best.operations, best.peak):
                        plans[mask] = Plan(cost, peak, [left.tree, right.tree])
            submask = (submask - 1) & mask
    return plans.get(full), {"reachable_subsets": len(plans), "candidate_splits": candidates}


def schedule(tree, count):
    """将二叉树的后序展开翻译为当前活跃表的相对位置。"""
    active = list(range(count))
    pairs = []

    def visit(node):
        if type(node) is int:
            return node
        left, right = (visit(child) for child in node)
        i, j = sorted((active.index(left), active.index(right)))
        pairs.append((i, j))
        merged = count + len(pairs) - 1
        active[i] = merged
        del active[j]
        return merged

    visit(tree)
    return pairs
