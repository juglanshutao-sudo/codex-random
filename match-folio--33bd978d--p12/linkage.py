"""Supervised field likelihood ratios and maximum-weight partial assignment."""
import csv
from collections import Counter
from difflib import SequenceMatcher
import hashlib
import io
import math
from pathlib import Path
import re
import unicodedata

FIELDS = ("name", "year", "place", "trade")
LEVELS = {"name": ("exact","near","different"), "year": ("exact","near","different"),
          "place": ("exact","different"), "trade": ("exact","different")}


def parse_csv(path, required):
    raw = Path(path).read_bytes()
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = reader.fieldnames or []
    missing = set(required) - set(header)
    if missing or len(set(header)) != len(header):
        raise ValueError(f"{path}: missing {sorted(missing)} or duplicate CSV headers")
    rows = []
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"{path}, line {reader.line_num}: wrong number of columns")
        rows.append({k: v.strip() for k, v in row.items()})
    return rows, hashlib.sha256(raw).hexdigest()


def ledger(path):
    rows, digest = parse_csv(path, ("id", *FIELDS, "source"))
    records = {}
    for row in rows:
        key = row["id"]
        if not key or key in records or not row["source"]:
            raise ValueError(f"{path}: blank/duplicate id or blank source at {key!r}")
        if row["year"] and not re.fullmatch("[0-9]{4}",row["year"]):
            raise ValueError(f"{path}: {key}: year needs four digits or blank")
        records[key] = {k:row[k] for k in ("id",*FIELDS,"source")}
    if not records:
        raise ValueError(f"{path}: empty ledger")
    return records, digest


def norm(s):
    decomposed = unicodedata.normalize("NFKD", s.casefold())
    return " ".join(re.findall(r"[^\W_]+","".join(c for c in decomposed if not unicodedata.combining(c))))


def levels(a, b):
    result = {}
    for field in FIELDS:
        x, y = norm(a[field]), norm(b[field])
        level = "different"
        if not x or not y:
            level = "missing"
        elif x == y:
            level = "exact"
        elif field == "year" and abs(int(x)-int(y)) <= 2:
            level = "near"
        elif field == "name" and (sorted(x.split()) == sorted(y.split())
                                  or SequenceMatcher(None, x, y, autojunk=False).ratio() >= .80):
            level = "near"
        result[field] = level
    return result


def fit(left_path, right_path, labels_path):
    left, lh = ledger(left_path)
    right, rh = ledger(right_path)
    labels, label_hash = parse_csv(labels_path, ("left_id","right_id","match"))
    seen, positives_l, positives_r = set(), set(), set()
    counts = {c:{f:Counter() for f in FIELDS} for c in (0,1)}
    totals = Counter()
    for row in labels:
        l, r, y = row["left_id"], row["right_id"], row["match"]
        if l not in left or r not in right or y not in ("0","1") or (l,r) in seen:
            raise ValueError(f"invalid, unknown or duplicate label: {l} / {r} / {y}")
        if y == "1":
            if l in positives_l or r in positives_r:
                raise ValueError("positive labels violate one-to-one assumption")
            positives_l.add(l)
            positives_r.add(r)
        seen.add((l,r))
        y = int(y)
        totals[y] += 1
        for f, level in levels(left[l],right[r]).items():
            if level != "missing":
                counts[y][f][level] += 1
    if not totals[0] or not totals[1]:
        raise ValueError("training requires both match=1 and match=0")
    params = {}
    for f in FIELDS:
        params[f] = {}
        for k in LEVELS[f]:
            m, u = [(counts[c][f][k]+1) / (counts[c][f].total()+len(LEVELS[f])) for c in (1,0)]
            params[f][k] = {"m":m,"u":u,"bits":math.log2(m/u)}
    return {"format":"folio-model/1", "counts":{"match":totals[1],"nonmatch":totals[0]},
            "training_sha256":{"left":lh,"right":rh,"labels":label_hash},"parameters":params}


def score(a, b, model, prior):
    lv = levels(a,b)
    weights = {f:0.0 if lv[f]=="missing" else model["parameters"][f][lv[f]]["bits"] for f in FIELDS}
    prior_bits = math.log2(prior/(1-prior))
    bits = prior_bits + sum(weights.values())
    probability = 1/(1+2**(-bits))
    return probability, lv, weights, bits


def assign(weights):
    """Hungarian shortest augmenting paths; private zero-weight dummy columns permit abstention."""
    n = len(weights)
    if not n or not weights[0]:
        return []
    real = len(weights[0])
    m = real+n
    u, v = [0.]*(n+1), [0.]*(m+1)
    p, way = [0]*(m+1), [0]*(m+1)
    for i in range(1,n+1):
        p[0] = i
        slack, used = [math.inf]*(m+1), [False]*(m+1)
        j = 0
        while True:
            used[j] = True
            row = p[j]
            best, nxt = math.inf, 0
            for k in range(1,m+1):
                if used[k]:
                    continue
                w = weights[row-1][k-1] if k <= real else 0
                rc = -w - u[row] - v[k]
                if rc < slack[k]:
                    slack[k], way[k] = rc, j
                if slack[k] < best:
                    best, nxt = slack[k], k
            for k in range(m+1):
                if used[k]:
                    u[p[k]] += best
                    v[k] -= best
                else:
                    slack[k] -= best
            j = nxt
            if not p[j]:
                break
        while j:
            p[j] = p[way[j]]
            j = way[j]
    return [(p[j]-1,j-1) for j in range(1,real+1) if p[j] and weights[p[j]-1][j-1] > 0]
