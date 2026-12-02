"""Resolve correction evidence as components of an account-local directed graph."""
from collections import defaultdict, deque
from decimal import Decimal, localcontext
import json

from ofx_reader import fixed


def cycle_groups(residual, children, parents):
    """Kosaraju's two iterative traversals identify strongly connected groups."""
    visited = set()
    finished = []
    for seed in residual:
        if seed in visited:
            continue
        visited.add(seed)
        stack = [(seed, iter(children[seed]))]
        while stack:
            key, followers = stack[-1]
            for follower in followers:
                if follower in residual and follower not in visited:
                    visited.add(follower)
                    stack.append((follower, iter(children[follower])))
                    break
            else:
                finished.append(key)
                stack.pop()
    groups = []
    for seed in reversed(finished):
        if seed not in visited:
            continue
        visited.remove(seed)
        group = {seed}
        stack = [seed]
        while stack:
            predecessors = parents[stack.pop()] & visited
            visited.difference_update(predecessors)
            group.update(predecessors)
            stack.extend(predecessors)
        if len(group) > 1 or seed in children[seed]:
            groups.append(sorted(group))
    return sorted(groups)


def classify(nodes, variants, children, parents):
    issues = []

    def flag(code, *ids):
        issues.append({"code": code, "ids": list(ids)})

    for key in sorted(nodes):
        records = variants.get(key, {})
        if not records:
            flag("missing-target", key)
        if len(records) > 1:
            flag("conflicting-fitid", key)
        if len(children[key]) > 1:
            flag("fork", key, *sorted(children[key]))
        if children[key] and any(v["fields"].get("CORRECTACTION") == "DELETE" for v in records.values()):
            flag("corrects-delete", key, *sorted(children[key]))
    currencies = {v["currency"] for key in nodes for v in variants.get(key, {}).values()}
    if len(currencies) > 1:
        flag("currency-change", *sorted(nodes))

    indegree = {k: len(parents[k]) for k in nodes}
    ready = deque(sorted(k for k in nodes if not indegree[k]))
    order = []
    while ready:
        key = ready.popleft()
        order.append(key)
        for follower in sorted(children[key]):
            indegree[follower] -= 1
            if not indegree[follower]:
                ready.append(follower)
    if len(order) < len(nodes):
        for group in cycle_groups({k for k in nodes if indegree[k]}, children, parents):
            flag("cycle", *group)
    return issues, order


def account_chains(account, variants):
    children, parents = defaultdict(set), defaultdict(set)
    for key, records in variants.items():
        for record in records.values():
            target = record["fields"].get("CORRECTFITID")
            if target is not None:
                children[target].add(key)
                parents[key].add(target)
    todo = set(variants) | set(children)
    for seed in sorted(todo):
        if seed not in todo:
            continue
        nodes = {seed}
        stack = [seed]
        todo.remove(seed)
        while stack:
            key = stack.pop()
            added = (children[key] | parents[key]) & todo
            stack.extend(added)
            nodes.update(added)
            todo.difference_update(added)
        issues, order = classify(nodes, variants, children, parents)
        result = dict(account._asdict())
        if issues:
            yield result | {"ids": sorted(nodes), "state": "held", "issues": issues}, None
            continue
        latest = next(iter(variants[order[-1]].values()))
        fields = latest["fields"]
        state = "deleted" if fields.get("CORRECTACTION") == "DELETE" else "active"
        active = None
        if state == "active":
            active = result | {"currency": latest["currency"], "fitid": order[-1], "root": order[0],
                               "posted": fields["DTPOSTED"], "type": fields["TRNTYPE"], "amount": fields["TRNAMT"],
                               "name": fields.get("NAME", ""), "memo": fields.get("MEMO", "")}
        yield result | {"ids": order, "state": state}, active


def fold(documents):
    groups = defaultdict(lambda: defaultdict(dict))
    totals = defaultdict(list)
    sources, active, events, chains, holds = [], [], [], [], []
    duplicates = 0
    for digest, names, version, statements in documents:
        source = {"sha256": digest, "names": names, "version": version, "statements": []}
        for index, (meta, rows) in enumerate(statements, 1):
            scope, currency = meta["account"], meta["currency"]
            totals[scope, currency]
            source["statements"].append(meta | {"account": scope._asdict(), "observations": len(rows)})
            for position, fields in enumerate(rows, 1):
                bucket = groups[scope][fields["FITID"]]
                signature = (currency, json.dumps(fields, sort_keys=True, ensure_ascii=False))
                if signature in bucket:
                    duplicates += 1
                variant = bucket.setdefault(signature, {"currency": currency, "fields": fields, "origins": []})
                variant["origins"].append({"source": digest, "statement": index, "position": position})
        sources.append(source)
    for scope, ids in sorted(groups.items()):
        for key, variants in sorted(ids.items()):
            events.append(scope._asdict() | {"fitid": key, "variants": [v for _, v in sorted(variants.items())]})
        for result, row in account_chains(scope, ids):
            if result["state"] == "held":
                holds.append(result)
            else:
                chains.append(result)
            if row is not None:
                active.append(row)
                totals[scope, row["currency"]].append(Decimal(row["amount"]))
    movements = []
    for (scope, currency), amounts in sorted(totals.items()):
        # N-32 inputs plus scaling between integer/fractional extremes and carry from all rows.
        with localcontext() as ctx:
            ctx.prec = 65 + len(str(len(amounts)))
            movement = fixed(sum(amounts, Decimal(0)))
        movements.append(scope._asdict() | {"currency": currency, "active": len(amounts), "movement": movement})
    active.sort(key=lambda r: tuple(r[k] for k in ("bankid", "branchid", "acctid", "accttype", "fitid")))
    return {"schema": 1, "sources": sources, "repeated_observations": duplicates, "active": active,
            "totals": movements, "chains": chains, "holds": holds, "events": events}
