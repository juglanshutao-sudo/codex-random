"""Finite trace words, Cartier–Foata layers, and replayable certificates."""
from bisect import bisect_left
from collections import Counter, defaultdict
from heapq import heappop, heappush


def layers(word, relation):
    """Track the highest earlier dependent occurrence, without materializing edges."""
    result = []
    latest = {}
    heights = []
    for token in word:
        masked = []
        while heights:
            negative, other = heights[0]
            if -negative != latest[other]:
                heappop(heights)
            elif other in relation[token]:
                masked.append(heappop(heights))
            else:
                break
        height = 1 - heights[0][0] if heights else 1
        for item in masked:
            heappush(heights, item)
        latest[token] = height
        heappush(heights, (-height, token))
        if height > len(result):
            result.append([])
        result[height - 1].append(token)
    return [sorted(clique) for clique in result]


class LivePositions:
    """Fenwick tree initially containing one occurrence at every source position."""
    def __init__(self, size):
        self.tree = [j & -j for j in range(size + 1)]

    def before(self, index):
        total = 0
        while index:
            total += self.tree[index]
            index -= index & -index
        return total

    def remove(self, index):
        index += 1
        while index < len(self.tree):
            self.tree[index] -= 1
            index += index & -index

    def select(self, rank):
        """Original index of the remaining occurrence at zero-based rank."""
        index = 0
        stride = 1 << ((len(self.tree) - 1).bit_length() - 1)
        while stride:
            nxt = index + stride
            if nxt < len(self.tree) and self.tree[nxt] <= rank:
                rank -= self.tree[nxt]
                index = nxt
            stride >>= 1
        return index


def position_lists(word):
    found = defaultdict(list)
    for i, token in enumerate(word):
        found[token].append(i)
    return found


def projection(left, right, letters):
    letters = sorted(letters)
    p = [token for token in left if token in letters]
    q = [token for token in right if token in letters]
    first = next((j for j, (a, b) in enumerate(zip(p, q)) if a != b), min(len(p), len(q)))
    return {"kind": "projection", "letters": letters, "left": p, "right": q,
            "first_difference": first}


def independent_before(index, neighbors, positions, consumed):
    total = 0
    for token in neighbors:
        seq = positions.get(token, ())
        start = consumed.get(token, 0)
        total += bisect_left(seq, index, lo=start) - start
    return total


def certificate(left, right, relation):
    counts_a, counts_b = Counter(left), Counter(right)
    if counts_a != counts_b:
        token = min(a for a in counts_a.keys() | counts_b.keys() if counts_a[a] != counts_b[a])
        return projection(left, right, [token])

    positions = position_lists(left)
    consumed = Counter()
    live = LivePositions(len(left))
    moves = []
    swaps = 0
    for end, token in enumerate(right):
        index = positions[token][consumed[token]]
        crossed = live.before(index)
        if crossed:
            if crossed != independent_before(index, relation[token], positions, consumed):
                # Only this first failure needs a scan of the whole alphabet.
                for other, sequence in positions.items():
                    used = consumed[other]
                    if other not in relation[token] and used < len(sequence) and sequence[used] < index:
                        return projection(left, right, [other, token])
                raise AssertionError("missing blocking letter")
            moves.append([end + crossed, end])
            swaps += crossed
        consumed[token] += 1
        live.remove(index)
    return {"kind": "swaps", "moves": moves, "adjacent_swaps": swaps}


def compare(left, right, relation):
    proof = certificate(left, right, relation)
    return {"format": "heaptrace/1", "equivalent": proof["kind"] == "swaps",
            "left_layers": layers(left, relation), "right_layers": layers(right, relation),
            "proof": proof}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def replay_certificate(left, right, relation, proof):
    """Interpret submitted source ranks. Check every crossed token in aggregate."""
    moves = proof["moves"]
    total = proof["adjacent_swaps"]
    require(isinstance(moves, list) and type(total) is int and total >= 0, "invalid move list or total")
    previous = -1
    for item in moves:
        require(isinstance(item, list) and len(item) == 2 and all(type(i) is int for i in item),
                "move must be [from, to] with integer indices")
        start, end = item
        require(previous < end < start < len(left), "move out of bounds or destination out of order")
        previous = end
    require(len(left) == len(right), "swap certificate changes word length")
    positions = position_lists(left)
    consumed = Counter()
    live = LivePositions(len(left))
    cursor = distance = 0
    for end, wanted in enumerate(right):
        start = end
        if cursor < len(moves) and moves[cursor][1] == end:
            start = moves[cursor][0]
            cursor += 1
        offset = start - end
        original_index = live.select(offset)
        actual = left[original_index]
        require(actual == wanted, f"wrong token at destination {end}")
        if offset:
            legal = independent_before(original_index, relation[actual], positions, consumed)
            require(legal == offset, f"dependent crossing at destination {end}")
        consumed[actual] += 1
        live.remove(original_index)
        distance += offset
    require(cursor == len(moves) and distance == total, "incorrect adjacent swap total")


def verify(left, right, relation, report):
    require(isinstance(report, dict) and set(report) == {
        "format", "equivalent", "left_layers", "right_layers", "proof"}, "invalid report fields")
    require(report["format"] == "heaptrace/1", "unknown certificate format")
    equivalent = report["equivalent"]
    require(type(equivalent) is bool, "equivalent must be boolean")
    proof = report["proof"]
    require(isinstance(proof, dict), "proof must be an object")
    if equivalent:
        require(set(proof) == {"kind", "moves", "adjacent_swaps"} and proof["kind"] == "swaps",
                "expected a swap certificate")
        replay_certificate(left, right, relation, proof)
    else:
        require(set(proof) == {"kind", "letters", "left", "right", "first_difference"}
                and proof["kind"] == "projection", "expected a projection certificate")
        letters = proof["letters"]
        require(isinstance(letters, list) and len(letters) in (1, 2)
                and all(isinstance(a, str) and a in relation for a in letters)
                and letters == sorted(set(letters)), "invalid projection letters")
        require(len(letters) == 1 or letters[1] not in relation[letters[0]],
                "projection must use dependent letters")
        wanted = projection(left, right, letters)
        require(wanted["left"] != wanted["right"], "projected words agree")
        require(type(proof["first_difference"]) is int and proof == wanted, "incorrect projection")
    require(report["left_layers"] == layers(left, relation)
            and report["right_layers"] == layers(right, relation), "incorrect Cartier–Foata layers")
    require((report["left_layers"] == report["right_layers"]) == equivalent, "inconsistent verdict")
