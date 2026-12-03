"""Verify a certificate algebraically, without the allocator or its pricing solver."""
from election import amount


def require(test, message):
    if not test:
        raise ValueError(message)


def fields(obj, expected, context):
    require(type(obj) is dict and set(obj) == set(expected), f"{context}: wrong fields")


def values(actual, correct, context):
    require(actual == {k: str(v) for k, v in correct.items()}, f"{context}: amount mismatch")


def verify(e, doc):
    fields(doc, ["rule", "election_sha256", "initial", "rounds", "stop"], "ledger")
    require(doc["rule"] == "mes-cost/lexical-id/no-completion/v1", "wrong rule")
    require(doc["election_sha256"] == e.fingerprint, "wrong election fingerprint")
    wallets = dict.fromkeys(e.voters, e.budget / len(e.voters))
    values(doc["initial"], wallets, "initial")
    remaining = set(e.costs)
    spent = 0
    require(type(doc["rounds"]) is list, "rounds must be a list")
    for n, step in enumerate(doc["rounds"], 1):
        tag = f"round {n}"
        fields(step, ["caps", "effective_votes", "tie", "winner", "payments", "after"], tag)
        fields(step["caps"], remaining, tag + " caps")
        scores = {}
        quotes = {}
        for p in remaining:
            balances = [wallets[v] for v in e.supporters[p]]
            quote = step["caps"][p]
            if quote is None:
                require(sum(balances) < e.costs[p], f"{tag}: falsely excluded {p}")
                continue
            q = amount(quote)
            require(quote == str(q) and 0 < q <= max(balances, default=0),
                    f"{tag}: {p} cap outside its strictly increasing range")
            require(sum(min(q, b) for b in balances) == e.costs[p], f"{tag}: {p} cap fails cost equation")
            quotes[p] = q
            scores[p] = e.costs[p] / q
        require(bool(scores), f"{tag}: empty affordable set")
        values(step["effective_votes"], scores, tag + " scores")
        high = max(scores.values())
        tied = sorted(p for p in scores if scores[p] == high)
        p = tied[0]
        require(step["tie"] == tied and step["winner"] == p, f"{tag}: wrong tie or winner")
        debit = {v: min(quotes[p], wallets[v]) for v in e.supporters[p]}
        values(step["payments"], debit, tag + " payments")
        for v in debit:
            wallets[v] -= debit[v]
        spent += e.costs[p]
        require(spent + sum(wallets.values()) == e.budget, tag + ": conservation failure")
        values(step["after"], wallets, tag + " after")
        remaining.remove(p)
    missing = {p: e.costs[p] - sum(wallets[v] for v in e.supporters[p]) for p in remaining}
    require(all(d > 0 for d in missing.values()), "ledger stopped with an affordable project")
    stop = doc["stop"]
    fields(stop, ["reason", "unspent", "shortfall"], "stop")
    funds = e.budget - spent
    reason = "budget-exhausted" if not funds else "all-funded" if not remaining else "support-shortfall"
    require(stop["reason"] == reason and stop["unspent"] == str(funds), "incorrect stop summary")
    values(stop["shortfall"], missing, "stop shortfalls")
