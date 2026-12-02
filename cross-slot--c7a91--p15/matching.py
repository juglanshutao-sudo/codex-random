"""Deterministic maximum matching and a checkable Hall-deficiency witness."""
from collections import deque


def maximum_matching(domains):
    """Find one distinct word per slot, or exhibit a deficient slot subset."""
    edges = {slot: sorted(words) for slot, words in domains.items()}
    assigned, owner = {}, {}

    def alternating(roots, augment):
        reached, via_word = set(roots), {}
        queue = deque(roots)
        while queue:
            slot = queue.popleft()
            for word in edges[slot]:
                if word == assigned.get(slot) or word in via_word:
                    continue
                via_word[word] = slot
                if word not in owner:
                    if not augment:
                        raise AssertionError("augmenting path after maximum matching")
                    while word is not None:
                        slot = via_word[word]
                        previous_word = assigned.get(slot)
                        assigned[slot] = word
                        owner[word] = slot
                        word = previous_word
                    return None
                next_slot = owner[word]
                if next_slot not in reached:
                    reached.add(next_slot)
                    queue.append(next_slot)
        return reached

    for root in edges:
        alternating([root], True)
    uncovered = [slot for slot in edges if slot not in assigned]
    witness = None
    if uncovered:
        reached = alternating(uncovered, False)
        neighbors = sorted({word for slot in reached for word in edges[slot]})
        witness = dict(slots=sorted(reached), words=neighbors,
                       shortage=len(reached) - len(neighbors))
    return dict(size=len(assigned), assignment=assigned, hall=witness)


def supported_words(domains, assignment):
    """Return edges that occur in some covering matching, given one such matching.

    Contract matched word/slot pairs. Giving a slot a different occupied word
    displaces that word's owner. The displacement succeeds on an alternating
    cycle or when the displaced owner can reach an unused word.
    """
    owners = {word: slot for slot, word in assignment.items()}
    neighbors = {s: set() for s in domains}
    reverse = {s: set() for s in domains}
    can_exit = set()
    for s, words in domains.items():
        for word in words:
            if word not in owners:
                can_exit.add(s)
            elif owners[word] != s:
                neighbors[s].add(owners[word])
                reverse[owners[word]].add(s)
    queue = deque(can_exit)
    while queue:
        for parent in reverse[queue.popleft()]:
            if parent not in can_exit:
                can_exit.add(parent)
                queue.append(parent)

    # Iterative Kosaraju traversal avoids Python recursion limits on large grids.
    finish, visited = [], set()
    for start in domains:
        if start in visited:
            continue
        visited.add(start)
        stack = [(start, iter(neighbors[start]))]
        while stack:
            node, children = stack[-1]
            child = next(children, None)
            if child is None:
                finish.append(node)
                stack.pop()
            elif child not in visited:
                visited.add(child)
                stack.append((child, iter(neighbors[child])))
    component = {}
    for start in reversed(finish):
        if start in component:
            continue
        component[start] = start
        pending = [start]
        while pending:
            for parent in reverse[pending.pop()]:
                if parent not in component:
                    component[parent] = start
                    pending.append(parent)
    return {s: {w for w in words if w not in owners or owners[w] in can_exit
                or component[s] == component[owners[w]]}
            for s, words in domains.items()}
