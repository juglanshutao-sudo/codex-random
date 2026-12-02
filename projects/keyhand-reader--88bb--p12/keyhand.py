"""Supervised straight-key timing model and exact finite-dictionary decoder."""
import hashlib
import heapq
import json
import math
import statistics

ALPHABET = dict(zip(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
    ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. "
    "--.- .-. ... - ..- ...- .-- -..- -.-- --.. ----- .---- ..--- ...-- "
    "....- ..... -.... --... ---.. ----.".split(), strict=True))
RATIOS = {"dot": 1, "dash": 3, "inner": 1, "letter": 3, "word": 7}
MAX_EVENTS = 2001


def normalize(text):
    if not isinstance(text, str) or not text.isascii():
        raise ValueError("text must contain ASCII letters, digits and spaces")
    normalized = " ".join(text.upper().split())
    if not normalized or any(c != " " and c not in ALPHABET for c in normalized):
        raise ValueError("expected letters A-Z, digits 0-9 and word spaces")
    return normalized


def labels(text):
    classes = []
    for i, word in enumerate(normalize(text).split()):
        if i:
            classes.append("word")
        for j, char in enumerate(word):
            if j:
                classes.append("letter")
            for k, mark in enumerate(ALPHABET[char]):
                if k:
                    classes.append("inner")
                classes.append("dot" if mark == "." else "dash")
    return classes


def positive(x):
    return type(x) in (int, float) and 0 < x <= 1e12


def trace(ms):
    if not isinstance(ms, list) or not (1 <= len(ms) <= MAX_EVENTS) or len(ms) % 2 != 1:
        raise ValueError(f"expected 1–{MAX_EVENTS} alternating durations, ending on a press")
    if not all(positive(x) and x >= 1e-6 for x in ms):
        raise ValueError("duration range is 1e-6 through 1e12 milliseconds")
    return [float(x) for x in ms]


def timing_id(ms):
    data = json.dumps(trace(ms), separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def validate_record(row, labelled=True):
    if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"].strip():
        raise ValueError("each recording needs a nonempty string id")
    ms = trace(row.get("ms"))
    if labelled:
        kinds = labels(row.get("text"))
        if len(kinds) != len(ms):
            raise ValueError(f"{row['id']}: transcript expects {len(kinds)} events, got {len(ms)}")
    return ms


def distribution(log_durations):
    return {"mu": statistics.fmean(log_durations),
            "sigma": max(0.12, statistics.pstdev(log_durations)), "n": len(log_durations)}


def log_density(log_x, z, sigma):
    return -0.5*z*z - math.log(sigma) - log_x - 0.5*math.log(2*math.pi)


def fit(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected a nonempty list of labelled recordings")
    values = {k: [] for k in RATIOS}
    sources = []
    seen = set()
    for row in rows:
        ms = validate_record(row)
        if row["id"] in seen:
            raise ValueError(f"duplicate recording id: {row['id']}")
        seen.add(row["id"])
        for k, x in zip(labels(row["text"]), ms, strict=True):
            values[k].append(math.log(x))
        sources.append({"id": row["id"], "text": normalize(row["text"]), "timing_sha256": timing_id(ms)})
    classes = {}
    for k, xs in values.items():
        if not xs:
            raise ValueError(f"calibration lacks {k} events; include multi-letter, multi-word practice")
        classes[k] = distribution(xs)
    return {"format": "keyhand-lognormal-v1", "classes": classes, "sources": sources}


def fixed(unit):
    if not positive(unit):
        raise ValueError("fixed unit must be a positive millisecond duration")
    classes = {k: {"mu": math.log(unit * ratio), "sigma": 0.24, "n": 0}
               for k, ratio in RATIOS.items()}
    return {"format": "keyhand-lognormal-v1", "classes": classes, "sources": []}


def log_add(a, b):
    if a == -math.inf:
        return b
    if b == -math.inf:
        return a
    return max(a, b) + math.log1p(math.exp(-abs(a - b)))


def emissions(model, ms, scale):
    if not isinstance(model, dict) or model.get("format") != "keyhand-lognormal-v1":
        raise ValueError("unrecognized timing model")
    classes = model.get("classes")
    if not isinstance(classes, dict) or set(classes) != set(RATIOS):
        raise ValueError("incomplete model classes")
    if not positive(scale):
        raise ValueError("pace scale must be positive")
    scores, zscores = [], []
    for observed in ms:
        log_x = math.log(observed)
        scores.append({})
        zscores.append({})
        for k, p in classes.items():
            if (not isinstance(p, dict) or type(p.get("mu")) not in (int, float)
                    or not (-100 <= p["mu"] <= 100) or not positive(p.get("sigma"))
                    or p["sigma"] < 1e-6):
                raise ValueError("invalid timing model parameters")
            z = (log_x - p["mu"] - math.log(scale)) / p["sigma"]
            zscores[-1][k] = z
            scores[-1][k] = log_density(log_x, z, p["sigma"])
    return scores, zscores


def decode(model, durations, dictionary, top=5, scale=1.0):
    ms = trace(durations)
    if not isinstance(dictionary, (list, tuple, set)):
        raise ValueError("dictionary must be a collection of words")
    words = sorted({normalize(w) for w in dictionary})
    if not words or any(" " in w for w in words):
        raise ValueError("dictionary requires a single word per entry")
    if type(top) is not int or not 1 <= top <= 20:
        raise ValueError("top must be from 1 to 20")
    scores, zscores = emissions(model, ms, scale)
    patterns = [(w, labels(w)) for w in words]
    # State i has consumed i complete events, including the preceding inter-word gap.
    # Final words consume their final press only. Every path represents one unique phrase.
    n = len(ms)
    total = [-math.inf] * (n + 1)
    total[0] = 0.0
    count = [0] * (n + 1)
    count[0] = 1
    best = [[] for _ in total]
    best[0] = [(0.0, "")]
    for i in range(0, n, 2):
        if total[i] == -math.inf:
            continue
        prefixes = heapq.nsmallest(top, best[i])
        best[i].clear()
        for word, kinds in patterns:
            j = i + len(kinds)
            if j > n:
                continue
            delta = sum(scores[i+t][k] for t, k in enumerate(kinds))
            if j < n:
                delta += scores[j]["word"]
                j += 1
            count[j] += count[i]
            total[j] = log_add(total[j], total[i] + delta)
            best[j].extend((cost - delta, (text + " " + word).lstrip()) for cost, text in prefixes)
            if len(best[j]) > 2 * top:
                best[j] = heapq.nsmallest(top, best[j])
    if not best[n]:
        return {"status": "no_match", "compatible_phrases": 0, "warnings": ["No vocabulary phrase consumes this number of presses."],
                "choices": [], "other_share": None, "segments": []}
    ranked = heapq.nsmallest(top, best[n])
    choices = [{"text": t, "log_likelihood": -cost, "share": min(1, math.exp(-cost-total[n]))}
               for cost, t in ranked]
    segments = []
    for i, k in enumerate(labels(choices[0]["text"])):
        segments.append({"index": i, "state": "up" if i % 2 else "down", "ms": ms[i],
                         "class": k, "z": zscores[i][k], "log_density": scores[i][k]})
    warnings = []
    if count[n] == 1:
        warnings.append("Only one vocabulary phrase fits the press count. Confirm the intended text.")
    if choices[0]["share"] < 0.8:
        warnings.append("Multiple vocabulary phrases fit these timings.")
    if any(abs(s["z"]) > 3.5 for s in segments):
        warnings.append("At least one event is outside the fitted timing range (|z| > 3.5).")
    return {"status": "review" if warnings else "decoded", "compatible_phrases": count[n],
            "share_scope": "Conditional on supplied vocabulary, press count, model and pace.", "choices": choices, "segments": segments,
            "other_share": max(0, 1 - sum(x["share"] for x in choices)), "warnings": warnings}
