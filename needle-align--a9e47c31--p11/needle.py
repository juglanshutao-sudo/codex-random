"""Needle Align • supervised length model and exact monotone inference."""
from array import array
from collections import Counter
from hashlib import sha256
from itertools import accumulate
import json
import math
import statistics
import unicodedata

MOVES = ((1, 1), (1, 2), (2, 1), (1, 0), (0, 1), (2, 2))
KEYS = tuple(f"{a}:{b}" for a, b in MOVES)
MAX_CELLS = 250_000
INF = float("inf")


def fingerprint(obj):
    return sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def segments(lines):
    if not isinstance(lines, list) or not all(isinstance(s, str) and s.strip() for s in lines):
        raise ValueError("segments must be a list of nonblank strings")
    return lines


def length(text):
    return sum(not c.isspace() for c in unicodedata.normalize("NFC", text))


def fit(docs):
    counts, ratios, ids, content_hashes = Counter(), [], [], []
    if not isinstance(docs, list):
        raise ValueError("expected a list of documents")
    for doc in docs:
        if not isinstance(doc["id"], str) or not doc["id"] or doc["id"] in ids:
            raise ValueError("each training document needs a unique nonempty id")
        ids.append(doc["id"])
        source, target = [], []
        for link in doc["links"]:
            s, t = segments(link["s"]), segments(link["t"])
            source.extend(s)
            target.extend(t)
            if (len(s), len(t)) not in MOVES:
                raise ValueError(f"unsupported training move in {doc['id']}")
            counts[f"{len(s)}:{len(t)}"] += 1
            if s and t:
                ratios.append(math.log(sum(map(length, t))/sum(map(length, s))))
        signature = fingerprint([source, target])
        if signature in content_hashes:
            raise ValueError("duplicate training document content")
        content_hashes.append(signature)
    if not ratios:
        raise ValueError("training requires at least one paired link")
    total = sum(counts.values())
    return {"format": "needle.length.v1", "train_ids": ids, "training_sha256": fingerprint(docs),
            "train_document_sha256": content_hashes,
            "links": total, "counts": {k: counts[k] for k in KEYS},
            "ratio": math.exp(statistics.mean(ratios)), "sigma": max(.12, statistics.pstdev(ratios)),
            "priors": {k: (counts[k]+.5)/(total+len(MOVES)*.5) for k in KEYS}}


def check_model(model):
    if model["format"] != "needle.length.v1":
        raise ValueError("unknown model format")
    vals = [model["ratio"], model["sigma"], *[model["priors"][k] for k in KEYS]]
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x <= 0 for x in vals):
        raise ValueError("model parameters must be positive finite numbers")
    if not math.isclose(sum(model["priors"][k] for k in KEYS), 1):
        raise ValueError("model priors must sum to one")


def logadd(a, b):
    if a == -INF:
        return b
    if b == -INF:
        return a
    high, low = max(a, b), min(a, b)
    return high + math.log1p(math.exp(low-high))


def solve(s, t, model):
    """Two-best Viterbi and exact edge marginals over every path in one tile."""
    n, m = len(s), len(t)
    width = m+1
    size = (n+1)*width
    if size > MAX_CELLS:
        raise ValueError(f"tile needs {size:,} cells (limit {MAX_CELLS:,}); add verified alignment locks")
    src = [0, *accumulate(map(length, s))]
    tgt = [0, *accumulate(map(length, t))]
    priors = [-math.log(model["priors"][k]) for k in KEYS]
    logratio, sigma = math.log(model["ratio"]), model["sigma"]

    def edge(i, j, k):
        a, b = MOVES[k]
        if a == 0 or b == 0:
            return priors[k]
        obs = math.log((tgt[j+b]-tgt[j])/(src[i+a]-src[i]))
        return priors[k]+0.5*((obs-logratio)/sigma)**2

    best, second = (array("d", [INF])*size for _ in range(2))
    first_ptr, second_ptr = (bytearray(size) for _ in range(2))
    alpha, beta = (array("d", [-INF])*size for _ in range(2))
    best[0] = alpha[0] = 0.
    for i in range(n+1):
        for j in range(m+1):
            u = i*width+j
            for k, (a,b) in enumerate(MOVES):
                if i+a > n or j+b > m:
                    continue
                v = u+a*width+b
                cost = edge(i, j, k)
                alpha[v] = logadd(alpha[v], alpha[u]-cost)
                candidate = best[u]+cost
                if candidate < best[v]:
                    second[v], second_ptr[v] = best[v], first_ptr[v]
                    best[v], first_ptr[v] = candidate, 2*k
                elif candidate < second[v]:
                    second[v], second_ptr[v] = candidate, 2*k
                candidate = second[u]+cost
                if candidate < second[v]:
                    second[v], second_ptr[v] = candidate, 2*k+1
    beta[-1] = 0.
    for i in reversed(range(n+1)):
        for j in reversed(range(m+1)):
            u = i*width+j
            for k, (a,b) in enumerate(MOVES):
                if i+a <= n and j+b <= m:
                    v = u+a*width+b
                    beta[u] = logadd(beta[u], beta[v]-edge(i,j,k))

    def trace(rank):
        links = []
        i, j = n, m
        while i or j:
            v = i*width+j
            pointer = (first_ptr, second_ptr)[rank][v]
            k, rank = divmod(pointer, 2)
            a,b = MOVES[k]
            left, top = i-a, j-b
            cost = edge(left,top,k)
            lp = alpha[left*width+top]-cost+beta[v]-alpha[-1]
            links.append({"span": [left,i,top,j], "posterior": math.exp(min(0.,lp)),
                          "cost": cost, "status": "inferred"})
            i,j = left,top
        return list(reversed(links))

    return best[-1], trace(0), (second[-1],trace(1)) if math.isfinite(second[-1]) else None


def align(source, target, model, locks=()):
    segments(source)
    segments(target)
    check_model(model)
    boundaries = []
    i, j = 0, 0
    for lock in locks:
        if not isinstance(lock, list) or len(lock)!=4 or any(type(k) is not int for k in lock):
            raise ValueError("each lock must be [source_start, source_end, target_start, target_end]")
        x, xx, y, yy = lock
        if not (i <= x <= xx <= len(source) and j <= y <= yy <= len(target)) or (xx-x,yy-y) not in MOVES:
            raise ValueError(f"crossing, unsupported, or out-of-range lock {lock}")
        boundaries.append((i, x, j, y, lock))
        i, j = xx, yy
    boundaries.append((i,len(source),j,len(target),None))

    links, alternatives = [], []
    total = 0.
    for x,xx,y,yy,lock in boundaries:
        cost, best, second = solve(source[x:xx], target[y:yy], model)

        def offset(items):
            for item in items:
                a,b,c,d = item["span"]
                item["span"] = [x+a,x+b,y+c,y+d]
            return items

        if second:
            alternatives.append((second[0]-cost,len(links),len(best),[z["span"] for z in offset(second[1])]))
        links.extend(offset(best))
        total += cost
        if lock:
            links.append({"span": lock,"posterior": 1., "cost": 0., "status": "locked"})
    alt = None
    if alternatives:
        delta, start, count, replacement = min(alternatives, key=lambda a: a[0])
        spans = [l["span"] for l in links]
        alt = {"cost": total+delta, "spans": spans[:start]+replacement+spans[start+count:]}
    for link in links:
        a,b,c,d = link["span"]
        link["source"], link["target"] = source[a:b], target[c:d]
    return {"format": "needle.alignment.v1", "document_sha256": fingerprint([source,target]),
            "model_sha256": fingerprint(model), "cost": total, "links": links, "alternative": alt}
