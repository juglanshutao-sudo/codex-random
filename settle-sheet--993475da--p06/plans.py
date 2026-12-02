"""Settlement plans for an unrestricted group with a single common currency."""
EXACT_LIMIT = 16

def greedy(balances):
    """Assign each opening debtor to opening creditors until their balances clear."""
    debt = sorted([(p,-v) for p,v in balances.items() if v < 0], key=lambda kv:(-kv[1],kv[0]))
    credit = sorted([(p,v) for p,v in balances.items() if v > 0], key=lambda kv:(-kv[1],kv[0]))
    moves = []
    i = j = 0
    while i < len(debt):
        payer, owes = debt[i]
        payee, due = credit[j]
        amt = min(owes, due)
        moves.append({"from":payer,"to":payee,"amount":amt})
        debt[i] = payer, owes-amt
        credit[j] = payee, due-amt
        i += amt == owes
        j += amt == due
    return moves

def minimum_partition(balances):
    """Recover an ordering with the maximum number of zero-sum prefix boundaries."""
    people = sorted(balances)
    size = 1 << len(people)
    sums = [0] * size
    closed = bytearray(size)
    last = bytearray(size)
    for mask in range(1,size):
        bit = mask & -mask
        sums[mask] = sums[mask ^ bit] + balances[people[bit.bit_length()-1]]
        choices = mask
        best = -1
        while choices:
            bit = choices & -choices
            score = closed[mask ^ bit]
            if score > best:
                best = score
                last[mask] = bit.bit_length()-1
            choices ^= bit
        closed[mask] = best + (sums[mask] == 0)
    # Removing the recorded last member walks one optimum ordering in reverse.
    components = []
    block = {}
    running = 0
    mask = size - 1
    while mask:
        index = last[mask]
        p = people[index]
        block[p] = balances[p]
        running += balances[p]
        if running == 0:
            components.append(block)
            block = {}
        mask ^= 1 << index
    return components

def make_plan(balances, requested):
    if requested not in ("auto","exact","greedy"):
        raise ValueError(f"unknown method {requested!r}")
    active = {p:n for p,n in balances.items() if n}
    if requested == "exact" and len(active) > EXACT_LIMIT:
        raise ValueError(f"exact accepts up to {EXACT_LIMIT} nonzero balances; got {len(active)}. Use auto or greedy.")
    minimum = max(sum(n < 0 for n in active.values()),sum(n > 0 for n in active.values()))
    participant_bound = minimum
    moves = greedy(active)
    method = "greedy"
    proof = "participant-bound" if len(moves) == minimum else "none"
    if proof == "none" and requested != "greedy" and len(active) <= EXACT_LIMIT:
        blocks = minimum_partition(active)
        moves = [move for block in blocks for move in greedy(block)]
        minimum = len(active) - len(blocks)
        method = "zero-sum-partition"
        proof = "participant-bound" if len(moves) == participant_bound else "zero-sum-partition"
    info = {"requested":requested,"method":method,"proof":proof,
            "nonzero":len(active),"lower_bound":minimum,"exact_limit":EXACT_LIMIT}
    return moves, info
