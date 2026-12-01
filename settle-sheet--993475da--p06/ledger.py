"""Input validation and exact trip accounting. All internal amounts are minor units."""
import hashlib
import json
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}\Z")
MONEY = re.compile(r"(0|[1-9][0-9]{0,17})(?:\.([0-9]+))?\Z", re.ASCII)

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result

def read_json(path):
    data = Path(path).read_bytes()
    def reject(token):
        raise ValueError(f"non-finite number {token}")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=reject), hashlib.sha256(data).hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def fields(obj, keys):
    require(isinstance(obj, dict), "expected JSON object")
    missing = set(keys) - set(obj)
    extra = set(obj) - set(keys)
    require(not missing and not extra, f"missing {sorted(missing)}, unexpected {sorted(extra)}")

def identifier(s):
    require(isinstance(s, str) and ID.fullmatch(s), f"invalid ID {s!r}")
    return s

def label(value):
    require(isinstance(value, str) and value.strip() and value.isprintable(), "expected single-line text")
    return value

def amount(value, digits):
    m = MONEY.fullmatch(value) if isinstance(value, str) else None
    require(m is not None, f"expected positive money string, got {value!r}")
    part = m.group(2) or ""
    require(len(part) <= digits, f"{value} exceeds currency precision ({digits})")
    n = int(m.group(1)) * 10 ** digits + int(part.ljust(digits, '0') or '0')
    require(n > 0, "money amounts must be positive")
    return n

def member_map(value, roster, parse):
    require(isinstance(value, dict) and value, "expected nonempty member map")
    result = {}
    for person, qty in sorted(value.items()):
        require(person in roster, f"unknown member {person!r}")
        result[person] = parse(qty)
    return result

def weight(value):
    require(type(value) is int and 0 < value <= 10**12, "weights must be positive integers <= 10^12")
    return value

def normalize(raw):
    fields(raw, ("version", "title", "currency", "digits", "members", "events"))
    require(type(raw["version"]) is int and raw["version"] == 1, "unsupported input version")
    label(raw["title"])
    require(isinstance(raw["currency"], str) and re.fullmatch("[A-Z]{3}", raw["currency"]), "expected a three-letter uppercase currency code")
    digits = raw["digits"]
    require(type(digits) is int and 0 <= digits <= 3, "digits must be 0, 1, 2 or 3")
    roster = raw["members"]
    require(isinstance(roster, dict) and roster, "expected at least one member")
    for key, name in roster.items():
        identifier(key)
        label(name)
    require(isinstance(raw["events"], list), "events must be an array")
    parse = lambda x: amount(x, digits)
    seen = set()
    charged = {}
    events = []
    for i, original in enumerate(raw["events"], 1):
        try:
            require(isinstance(original, dict), "expected event object")
            e = original.copy()
            kind = e.get("type")
            require(kind in ("expense", "refund", "payment"), f"unknown event type {kind!r}")
            event_fields = {"expense":["paid","weights"], "refund":["expense","received"], "payment":["from","to","amount"]}
            fields(e, ["id", "type", "note"] + event_fields[kind])
            key = identifier(e["id"])
            label(e["note"])
            require(key not in seen, f"duplicate event {key}")
            seen.add(key)
            if kind == "expense":
                e["paid"] = member_map(e["paid"], roster, parse)
                e["weights"] = member_map(e["weights"], roster, weight)
                charged[key] = sum(e["paid"].values())
            elif kind == "refund":
                ref = identifier(e["expense"])
                require(ref in charged, f"{ref} must refer to a prior expense")
                e["received"] = member_map(e["received"], roster, parse)
                charged[ref] -= sum(e["received"].values())
                require(charged[ref] >= 0, f"refund exceeds remaining expense {ref}")
            else:
                for name in ("from","to"):
                    require(identifier(e[name]) in roster, f"unknown member {e[name]!r}")
                require(e["from"] != e["to"], "self payment")
                e["amount"] = parse(e["amount"])
            events.append(e)
        except ValueError as exc:
            raise ValueError(f"event {i}: {exc}") from exc
    return events

def split(total, weights, cursors):
    """Hamilton allocation with cyclic priority when a tied remainder straddles the cutoff."""
    denominator = sum(weights.values())
    portions = {p: divmod(total * w, denominator) for p, w in weights.items()}
    owed = {p: pair[0] for p, pair in portions.items()}
    left = total - sum(owed.values())
    for r in sorted({pair[1] for pair in portions.values()}, reverse=True):
        if not left:
            break
        names = tuple(sorted(p for p, pair in portions.items() if pair[1] == r))
        count = min(len(names), left)
        offset = cursors.get(names, 0) if count < len(names) else 0
        for i in range(count):
            owed[names[(offset+i) % len(names)]] += 1
        if count < len(names):
            cursors[names] = (offset+count) % len(names)
        left -= count
    return owed

def credit_target(owed, total):
    """Compute a prefix of the highest-averages sequence without visiting every cent."""
    face = sum(owed.values())
    out = {p: total * n // face for p,n in owed.items()}
    for _ in range(total - sum(out.values())):
        person = min(owed, key=lambda p: (-Fraction(owed[p], out[p] + 1), p))
        out[person] += 1
    return out

def settlement(balances):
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

def tally(raw, digest):
    events = normalize(raw)
    balances = dict.fromkeys(sorted(raw["members"]), 0)
    entries, charges, cursors = [], {}, {}
    for e in events:
        kind = e["type"]
        row = {k:e[k] for k in ("id","type","note")}
        delta = Counter()
        if kind == "expense":
            paid = e["paid"]
            total = sum(paid.values())
            owed = split(total, e["weights"], cursors)
            charges[e["id"]] = owed, dict.fromkeys(owed, 0)
            row.update(amount=total, paid=paid, weights=e["weights"], shares=owed)
            delta.update(paid)
            delta.subtract(owed)
        elif kind == "refund":
            got = e["received"]
            total = sum(got.values())
            ref = e["expense"]
            owed, previous = charges[ref]
            target = credit_target(owed, total + sum(previous.values()))
            shares = {p: target[p]-previous[p] for p in owed}
            charges[ref] = owed, target
            row.update(amount=total, received=got, expense=ref, shares=shares)
            delta.update(shares)
            delta.subtract(got)
        else:
            row.update({k:e[k] for k in ("from","to","amount")})
            delta[e["from"]] += e["amount"]
            delta[e["to"]] -= e["amount"]
        row["delta"] = dict(sorted(delta.items()))
        for p,v in delta.items():
            balances[p] += v
        entries.append(row)
    return {"format":"settle-sheet/1","source_sha256":digest,"title":raw["title"],
            "currency":raw["currency"],"digits":raw["digits"],"members":raw["members"],
            "entries":entries,"balances":balances,"transfers":settlement(balances)}
