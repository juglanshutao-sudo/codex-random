"""Produce an auditable cost-satisfaction MES ledger."""
from price import cap

RULE = "mes-cost/lexical-id/no-completion/v1"


def amounts(values):
    return {key: str(value) for key, value in values.items()}


def solve(e):
    wallets = dict.fromkeys(e.voters, e.budget / len(e.voters))
    ledger = {"rule": RULE, "election_sha256": e.fingerprint, "initial": amounts(wallets), "rounds": []}
    remaining = set(e.costs)
    while remaining:
        caps = {p: cap((wallets[v] for v in e.supporters[p]), e.costs[p]) for p in sorted(remaining)}
        scores = {p: e.costs[p] / q for p, q in caps.items() if q is not None}
        if not scores:
            break
        best = max(scores.values())
        ties = sorted(p for p, score in scores.items() if score == best)
        winner = ties[0]
        pay = {v: min(caps[winner], wallets[v]) for v in e.supporters[winner]}
        for v, debit in pay.items():
            wallets[v] -= debit
        ledger["rounds"].append({
            "caps": {p: str(q) if q is not None else None for p, q in caps.items()},
            "effective_votes": amounts(scores), "tie": ties, "winner": winner,
            "payments": amounts(pay), "after": amounts(wallets),
        })
        remaining.remove(winner)
    funds = sum(wallets.values())
    deficits = {p: e.costs[p] - sum(wallets[v] for v in e.supporters[p]) for p in sorted(remaining)}
    reason = "budget-exhausted" if funds == 0 else "all-funded" if not remaining else "support-shortfall"
    ledger["stop"] = {"reason": reason, "unspent": str(funds), "shortfall": amounts(deficits)}
    return ledger
