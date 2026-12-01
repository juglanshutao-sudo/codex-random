"""Verify the disclosed allocations and replay postings independently of the producer."""
from collections import Counter, defaultdict
from fractions import Fraction
from ledger import fields, normalize, require

def same(actual, expected, where):
    # JSON booleans and numbers compare equal in Python. Enforce exact value types.
    if type(actual) is not type(expected):
        raise ValueError(f"{where}: wrong value type")
    if isinstance(expected, dict):
        fields(actual, expected.keys())
        for k,v in expected.items():
            same(actual[k], v, f"{where}/{k}")
    elif isinstance(expected, list):
        require(len(actual) == len(expected), f"{where}: wrong length")
        for i,v in enumerate(expected):
            same(actual[i], v, f"{where}/{i}")
    else:
        require(actual == expected, f"{where}: expected {expected!r}, got {actual!r}")

def check(raw, digest, result):
    events = normalize(raw)
    meta = {"format":"settle-sheet/1","title":raw["title"],"currency":raw["currency"],
            "digits":raw["digits"],"members":raw["members"],"source_sha256":digest}
    fields(result, [*meta, "entries","balances","transfers"])
    for k,v in meta.items():
        same(result[k], v, k)
    rows = result["entries"]
    require(isinstance(rows,list) and len(rows) == len(events), "wrong number of entries")
    balances = dict.fromkeys(raw["members"],0)
    caps, refunded, cursors = {}, {}, defaultdict(int)
    for e,row in zip(events,rows):
        key = e["id"]
        expected = {k:e[k] for k in ("id","note","type")}
        delta = Counter()
        if e["type"] == "payment":
            expected.update({k:e[k] for k in ("amount","from","to")})
            delta[e["from"]] += e["amount"]
            delta[e["to"]] -= e["amount"]
        elif e["type"] == "expense":
            total = sum(e["paid"].values())
            weights = e["weights"]
            quotas = {p:Fraction(n*total,sum(weights.values())) for p,n in weights.items()}
            share = {p:int(x) for p,x in quotas.items()}
            groups = defaultdict(list)
            for p,x in quotas.items():
                groups[x-int(x)].append(p)
            missing = total - sum(share.values())
            for frac in sorted(groups,reverse=True):
                group = tuple(sorted(groups[frac]))
                if missing < len(group):
                    offset = cursors[group]
                    chosen = (group[offset:] + group[:offset])[:missing]
                    cursors[group] = (offset+missing) % len(group)
                else:
                    chosen = group
                for p in chosen:
                    share[p] += 1
                missing -= len(chosen)
                if not missing:
                    break
            expected.update(amount=total,paid=e["paid"],weights=weights,shares=share)
            caps[key] = share
            refunded[key] = Counter()
            delta.update(e["paid"])
            delta.subtract(share)
        else:
            ref = e["expense"]
            require(isinstance(row,dict) and isinstance(row.get("shares"),dict), f"{key}: missing refund shares")
            reward = row["shares"]
            fields(reward, caps[ref])
            require(all(type(n) is int and n >= 0 for n in reward.values()), f"{key}: invalid refund credits")
            total = sum(e["received"].values())
            require(sum(reward.values()) == total, f"{key}: credits do not sum to refund")
            sofar = refunded[ref]
            sofar.update(reward)
            for p,n in sofar.items():
                require(n <= caps[ref][p], f"{key}: {p} exceeds original share")
            # Every selected quotient precedes every unselected one, including ID ties.
            selected = [(-Fraction(caps[ref][p],n),p) for p,n in sofar.items() if n]
            waiting = [(-Fraction(cap,sofar[p]+1),p) for p,cap in caps[ref].items() if sofar[p] < cap]
            require(not waiting or max(selected) < min(waiting), f"{key}: credit priority mismatch")
            expected.update(amount=total,received=e["received"],expense=ref,shares=reward)
            delta.update(reward)
            delta.subtract(e["received"])
        expected["delta"] = dict(delta)
        same(row, expected, key)
        for p,n in delta.items():
            balances[p] += n
    same(result["balances"],balances,"balances")
    require(isinstance(result["transfers"],list), "transfers must be an array")
    for i,move in enumerate(result["transfers"]):
        fields(move, ("from","to","amount"))
        a,b,n = move["from"],move["to"],move["amount"]
        require(type(a) is str and a in balances and type(b) is str and b in balances, f"transfer {i+1}: unknown participant")
        require(type(n) is int and 0 < n <= min(-balances[a],balances[b]), f"transfer {i+1}: wrong amount or direction")
        balances[a] += n
        balances[b] -= n
    require(all(n==0 for n in balances.values()), "transfers leave a residual balance")
