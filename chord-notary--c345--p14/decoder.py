"""Supervised HMM: Viterbi path and exact forward-backward marginals."""
import math

from core import emissions, local


def logsum(values):
    values = list(values)
    m = max(values)
    return m + math.log(sum(math.exp(v - m) for v in values))


def sounding(model, frames):
    labels = model["labels"]
    states = range(len(labels))
    trans = [[math.log(x) for x in row] for row in model["transition"]]
    emit = [emissions(model, x) for x in frames]
    start = [math.log(p) + emit[0][k] for k, p in enumerate(model["initial"])]
    forward, best, links = [start], start, []
    for row in emit[1:]:
        choices = [[best[i] + trans[i][j] for i in states] for j in states]
        links.append([max(states, key=c.__getitem__) for c in choices])
        best = [row[j] + max(choices[j]) for j in states]
        prev = forward[-1]
        forward.append([row[j] + logsum(prev[i] + trans[i][j] for i in states) for j in states])
    path = [max(states, key=best.__getitem__)]
    for pointer in reversed(links):
        path.append(pointer[path[-1]])
    path.reverse()
    backward = [[0.0] * len(labels)]
    for row in reversed(emit[1:]):
        nxt = backward[-1]
        backward.append([logsum(trans[i][j] + row[j] + nxt[j] for j in states) for i in states])
    backward.reverse()
    for t, (idx, weights, a, b) in enumerate(zip(path, frames, forward, backward)):
        joint = [x + y for x, y in zip(a, b)]
        total = logsum(joint)
        probs = [math.exp(v - total) for v in joint]
        ranking = sorted(states, key=probs.__getitem__, reverse=True)
        independent = local(model, weights)
        novelty = sum(w for w, p in zip(weights, model["emission"][idx]) if p < 0.08) / sum(weights)
        flags = []
        if sum(w > 0 for w in weights) <= 2:
            flags.append("音级稀少")
        if probs[idx] < 0.72:
            flags.append("候选接近")
        if novelty >= 0.25:
            flags.append("音级偏离")
        if independent != labels[idx]:
            flags.append("上下文改判")
        context = {"from": labels[path[t - 1]] if t else "START",
                   "probability": model["transition"][path[t - 1]][idx] if t else model["initial"][idx]}
        yield {"model_label": labels[idx], "local_label": independent, "flags": flags,
               "posterior": {labels[k]: round(probs[k], 8) for k in ranking},
               "context": context, "unsupported_share": round(novelty, 6)}


def decode(model, frames):
    result = []
    begin = 0
    for t in range(len(frames) + 1):
        if t < len(frames) and any(frames[t]):
            continue
        if t > begin:
            result.extend(sounding(model, frames[begin:t]))
        if t < len(frames):
            result.append({"model_label": "N", "local_label": "N", "flags": [],
                           "posterior": {"N": 1.0}, "context": {"from": "SILENCE", "probability": 1.0},
                           "unsupported_share": 0.0})
        begin = t + 1
    return result
