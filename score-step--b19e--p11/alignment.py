"""Conditional sequence alignment, with exact inference on a monotone edit lattice."""
import hashlib
import json
import math
from collections import defaultdict
from dataclasses import dataclass
from numbers import Real

FEATURES = (
    "pair", "pitch_equal", "pitch_one", "pitch_two", "pitch_three_to_five",
    "pitch_far", "phase_distance", "delete", "insert", "insert_close_neighbor",
)
MOVES = (("M", 1, 1), ("D", 1, 0), ("I", 0, 1))
LIMIT = 80000


def notes(value, name):
    if not isinstance(value, list):
        raise ValueError(f"{name} must be an array of [MIDI pitch, onset]")
    result = []
    for entry in value:
        if not isinstance(entry, list) or len(entry) != 2:
            raise ValueError(f"invalid {name} note {entry!r}")
        pitch, onset = entry
        if type(pitch) is not int or not 0 <= pitch <= 127:
            raise ValueError("MIDI pitch must be an integer from 0 to 127")
        if isinstance(onset, bool) or not isinstance(onset, Real) or not math.isfinite(onset):
            raise ValueError("onset must be finite")
        if result and onset <= result[-1][1]:
            raise ValueError(f"{name} onsets must strictly increase (single voice)")
        result.append((pitch, onset))
    return result


def phases(seq):
    if len(seq) < 2:
        return [0.5] * len(seq)
    first, last = seq[0][1], seq[-1][1]
    span = last - first
    if not math.isfinite(span):
        raise ValueError("onset span must be finite")
    return [(n[1] - first) / span for n in seq]


def fingerprint(score):
    origin = score[0][0] if score else 0
    shape = [(n[0] - origin, round(t, 8)) for n, t in zip(score, phases(score))]
    return hashlib.sha256(json.dumps(shape).encode()).hexdigest()


def check(record, labeled=False):
    if not isinstance(record, dict) or not isinstance(record.get("piece"), str) or not record["piece"].strip():
        raise ValueError("each take requires a nonempty piece name")
    score = notes(record.get("score"), "score")
    perf = notes(record.get("performance"), "performance")
    if (len(score) + 1) * (len(perf) + 1) > LIMIT:
        raise ValueError(f"lattice exceeds {LIMIT} cells; work with a shorter excerpt")
    if labeled:
        list(steps(record.get("path"), len(score), len(perf)))
    return score, perf


def steps(path, n, m):
    if not isinstance(path, str) or any(op not in "MDI" for op in path):
        raise ValueError("path must be a string of M, D, I edits")
    i = j = 0
    for op in path:
        i += op != "I"
        j += op != "D"
        if i > n or j > m:
            raise ValueError("path walks beyond the supplied notes")
        yield op, i, j
    if (i, j) != (n, m):
        raise ValueError("path must consume every score and performance note")


@dataclass(frozen=True)
class Edge:
    source: int
    op: str
    features: tuple


def anchor_stages(length, ids):
    positions = set(ids)
    stage = 0
    result = []
    for i in range(length + 1):
        stage += i in positions
        result.append(stage)
    return result


class Lattice:
    def __init__(self, record, anchors=()):
        score, perf = check(record)
        self.n, self.m = len(score), len(perf)
        self.width = self.m + 1
        prev_s = prev_p = 0
        for s, p in anchors:
            if type(s) is not int or type(p) is not int or not (prev_s < s <= self.n and prev_p < p <= self.m):
                raise ValueError("anchors must be in range and strictly increasing on both sides")
            prev_s, prev_p = s, p
        score_stage = anchor_stages(self.n, (s for s, p in anchors))
        perf_stage = anchor_stages(self.m, (p for s, p in anchors))
        self.incoming = []
        sp, pp = phases(score), phases(perf)
        for i in range(self.n + 1):
            for j in range(self.width):
                cell = i * self.width + j
                edges = []
                # A valid prefix has consumed the same number of confirmed pairs
                # on both sides. Crossing a boundary therefore forces its M edge.
                if score_stage[i] != perf_stage[j]:
                    self.incoming.append(edges)
                    continue
                if i and j and score_stage[i-1] == perf_stage[j-1]:
                    delta = abs(score[i-1][0] - perf[j-1][0])
                    bucket = 1 + (delta > 0) + (delta > 1) + (delta > 2) + (delta > 5)
                    features = ((0, 1), (bucket, 1), (6, abs(sp[i-1] - pp[j-1])))
                    edges.append(Edge(cell-self.width-1, "M", features))
                if i and score_stage[i-1] == perf_stage[j]:
                    edges.append(Edge(cell-self.width, "D", ((7, 1),)))
                if j and score_stage[i] == perf_stage[j-1]:
                    gaps = []
                    if j > 1:
                        gaps.append(pp[j-1] - pp[j-2])
                    if j < self.m:
                        gaps.append(pp[j] - pp[j-1])
                    # Compare the closest local gap to an average inter-onset interval.
                    close = max(0., 1 - min(gaps) * (self.m - 1)) if gaps else 0.
                    edges.append(Edge(cell-1, "I", ((8, 1), (9, close))))
                self.incoming.append(edges)

    def weights(self, parameters):
        return [[sum(parameters[k] * x for k, x in edge.features) for edge in edges]
                for edges in self.incoming]

    def observed(self, path):
        counts = [0.] * len(FEATURES)
        for op, i, j in steps(path, self.n, self.m):
            edge = next(e for e in self.incoming[i*self.width+j] if e.op == op)
            for k, x in edge.features:
                counts[k] += x
        return counts

    def best(self, weights):
        scores = [0.]
        parents = [None]
        for cell, incoming in enumerate(self.incoming[1:], 1):
            if not incoming:
                scores.append(-math.inf)
                parents.append(None)
                continue
            choices = [scores[e.source] + w for e, w in zip(incoming, weights[cell])]
            winner = max(range(len(choices)), key=choices.__getitem__)
            scores.append(choices[winner])
            parents.append(incoming[winner])
        cell = len(scores) - 1
        reverse = []
        while cell:
            edge = parents[cell]
            reverse.append(edge.op)
            cell = edge.source
        return "".join(reversed(reverse)), scores[-1]

    def distribution(self, weights):
        """Return log partition and unconditioned posterior mass on each lattice edge."""
        alpha = [0.]
        for incoming, values in zip(self.incoming[1:], weights[1:]):
            if not incoming:
                alpha.append(-math.inf)
                continue
            terms = [alpha[e.source] + w for e, w in zip(incoming, values)]
            hi = max(terms)
            alpha.append(hi + math.log(sum(math.exp(t-hi) for t in terms)))
        beta = [-math.inf] * len(alpha)
        beta[-1] = 0.
        for cell in range(len(alpha)-1, 0, -1):
            for edge, w in zip(self.incoming[cell], weights[cell]):
                a, b = beta[edge.source], beta[cell] + w
                hi = max(a, b)
                beta[edge.source] = hi + math.log1p(math.exp(min(a, b)-hi))
        posterior = []
        for cell, (incoming, values) in enumerate(zip(self.incoming, weights)):
            posterior.append([math.exp(min(0., alpha[e.source]+w+beta[cell]-alpha[-1]))
                              for e, w in zip(incoming, values)])
        return alpha[-1], posterior


def train(records, epochs=80, penalty=0.01):
    """Full-batch conditional log likelihood with L2 penalty and AdaGrad."""
    if not records or not 1 <= epochs <= 10000:
        raise ValueError("need labeled takes and 1..10000 epochs")
    items, pieces, prints = [], set(), set()
    for rec in records:
        score, _ = check(rec, True)
        lat = Lattice(rec)
        items.append((lat, lat.observed(rec["path"])))
        pieces.add(rec["piece"])
        prints.add(fingerprint(score))
    params = [0.] * len(FEATURES)
    accum = [1e-8] * len(FEATURES)
    for _ in range(epochs):
        grad = [-penalty * x for x in params]
        for lat, obs in items:
            _, posterior = lat.distribution(lat.weights(params))
            expected = [0.] * len(FEATURES)
            for incoming, probs in zip(lat.incoming, posterior):
                for edge, prob in zip(incoming, probs):
                    for k, value in edge.features:
                        expected[k] += value * prob
            for k in range(len(params)):
                grad[k] += (obs[k] - expected[k]) / len(items)
        for k, g in enumerate(grad):
            accum[k] += g*g
            params[k] += 0.65 * g / math.sqrt(accum[k])
    return {"format":"score-step-crf-v1", "epochs":epochs, "regularization":penalty,
            "takes":len(items), "pieces":sorted(pieces), "score_sha256":sorted(prints),
            "weights":dict(zip(FEATURES, params))}


def parameters(model):
    if not isinstance(model, dict) or model.get("format") != "score-step-crf-v1":
        raise ValueError("unknown model format")
    weights = model.get("weights")
    if not isinstance(weights, dict) or set(weights) != set(FEATURES):
        raise ValueError("wrong model features")
    if any(isinstance(x, bool) or not isinstance(x, Real) or not math.isfinite(x) or abs(x) > 10000
           for x in weights.values()):
        raise ValueError("invalid model weight")
    for key in ("pieces", "score_sha256"):
        if not isinstance(model.get(key), list) or not all(isinstance(s, str) for s in model[key]):
            raise ValueError("model lacks training provenance")
    return [weights[k] for k in FEATURES]


def note_key(op, i, j):
    return (i if op != "I" else None, j if op != "D" else None)


def decode(record, params, anchors=()):
    anchors = tuple(anchors)
    lat = Lattice(record, anchors)
    weights = lat.weights(params)
    path, best_score = lat.best(weights)
    logz, posterior = lat.distribution(weights)
    mass = defaultdict(float)
    for cell, (edges, probs) in enumerate(zip(lat.incoming, posterior)):
        i, j = divmod(cell, lat.width)
        for edge, prob in zip(edges, probs):
            mass[note_key(edge.op, i, j)] += prob
    rows = []
    score, perf = record["score"], record["performance"]
    for op, i, j in steps(path, lat.n, lat.m):
        s, p = note_key(op, i, j)
        label = {"D":"omission", "I":"insertion"}.get(op)
        if label is None:
            label = "match" if score[s-1][0] == perf[p-1][0] else "substitution"
        rows.append({"score_id":s, "performance_id":p, "event":label,
                     "posterior":min(1.,mass[s,p])})
    return {"piece":record["piece"], "take":record.get("take",""), "path":path,
            "path_posterior":math.exp(min(0.,best_score-logz)), "anchors":list(anchors), "rows":rows}


# Negative fixed unit edit costs. Other features contribute zero.
BASELINE = [0., 0., -1., -1., -1., -1., 0., -1., -1., 0.]
