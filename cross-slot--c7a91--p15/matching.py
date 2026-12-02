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
