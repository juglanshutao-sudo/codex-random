"""IBM Model 1 on pretokenized, sentence-aligned text. Positions are zero based."""
from collections import defaultdict
from hashlib import sha256
import json
import math
import re
import unicodedata

NULL = ""  # split() cannot produce an empty token
SCHEMA = "word-pair-ibm1/1"


def tokens(text):
    words = unicodedata.normalize("NFC", text).split()
    if not words:
        raise ValueError("句子为空，请提供已分词文本")
    return words


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, separators=(",", ":"),
                             sort_keys=True).encode()).hexdigest()


def links(text, source, target):
    result = set()
    for item in text.split():
        if not re.fullmatch(r"[0-9]+-[0-9]+", item):
            raise ValueError(f"词边应为 i-j，收到 {item!r}")
        i, j = map(int, item.split("-"))
        if i >= len(source) or j >= len(target):
            raise ValueError(f"词边 {item} 超出 {len(source)} × {len(target)} 的范围")
        if (i, j) in result:
            raise ValueError(f"重复词边 {item}")
        result.add((i, j))
    return result


def read_pairs(path, *, gold=False):
    pairs = []
    with open(path, encoding="utf-8-sig") as stream:
        for line, raw in enumerate(stream, 1):
            fields = raw.rstrip("\r\n").split("\t")
            try:
                if len(fields) != (3 if gold else 2):
                    raise ValueError(f"需要 {3 if gold else 2} 个制表符分隔字段")
                src, tgt = map(tokens, fields[:2])
                pairs.append((src, tgt, links(fields[2], src, tgt)) if gold else (src, tgt))
            except ValueError as exc:
                raise ValueError(f"{path} 第 {line} 行：{exc}") from exc
    if not pairs:
        raise ValueError(f"{path} 未含句对")
    return pairs


def fit_direction(pairs, iterations):
    vocab = {word for _, target in pairs for word in target}
    initial = 1 / len(vocab)
    table = {}
    history = []
    for step in range(iterations + 1):
        counts = defaultdict(lambda: defaultdict(float))
        log_prob = 0.0
        for src, tgt in pairs:
            positions = [NULL, *src]
            for word in tgt:
                weights = ([initial] * len(positions) if step == 0 else
                           [table[s][word] for s in positions])
                total = sum(weights)
                log_prob += math.log(total / len(positions))
                if step < iterations:
                    for s, weight in zip(positions, weights):
                        counts[s][word] += weight / total
        history.append(log_prob)
        if step < iterations:
            table = {}
            for s, row in counts.items():
                total = sum(row.values())
                table[s] = {t: n / total for t, n in row.items()}
    return table, history


def train(pairs, iterations):
    if not 1 <= iterations <= 200:
        raise ValueError("EM 轮数须在 1 到 200 之间")
    direct, d_log = fit_direction(pairs, iterations)
    reverse, r_log = fit_direction([(t, s) for s, t in pairs], iterations)
    return {"schema": SCHEMA, "iterations": iterations, "sentence_count": len(pairs),
            "train_pair_ids": sorted({digest([s, t]) for s, t in pairs}),
            "forward": direct, "reverse": reverse,
            "log_likelihood": {"forward": d_log, "reverse": r_log}}


def infer_direction(table, src, tgt):
    result = []
    for j, word in enumerate(tgt):
        weights = [table.get(s, {}).get(word, 0.0) for s in [NULL, *src]]
        total = sum(weights)
        row = {"index": j, "word": word, "best": None, "posterior": [],
               "status": "oov" if word not in table[NULL] else "no-evidence"}
        if total > 0:
            probs = [w / total for w in weights]
            ranked = sorted(range(len(probs)), key=lambda k: -probs[k])
            best, runner = ranked[:2]
            margin = probs[best] - probs[runner]
            tied = math.isclose(probs[best], probs[runner], rel_tol=1e-12, abs_tol=1e-15)
            if tied:
                status = "tie"
            elif best == 0:
                status = "null"
            elif margin < 0.15:
                status = "close"
            else:
                status = "linked"
            row.update(best=best - 1 if best and not tied else None, status=status,
                       margin=margin, posterior=probs)
        result.append(row)
    return result


def alignment(model, src, tgt):
    forward = infer_direction(model["forward"], src, tgt)
    reverse = infer_direction(model["reverse"], tgt, src)
    f = {(row["best"], row["index"]) for row in forward if row["best"] is not None}
    r = {(row["index"], row["best"]) for row in reverse if row["best"] is not None}
    return {"source": src, "target": tgt, "forward": forward, "reverse": reverse,
            "forward_links": sorted(f), "reverse_links": sorted(r),
            "intersection": sorted(f & r), "disagreement": sorted(f ^ r)}


def symmetrize(forward, reverse, method):
    """Return selected edges and the stage that first admitted each extra edge."""
    f, r = set(forward), set(reverse)
    selected = f & r
    if method == "intersection":
        return sorted(selected), {}
    if method == "union":
        return sorted(f | r), {"union": sorted(f ^ r)}
    if method != "grow-diag-final":
        raise ValueError(f"未知对称化方法 {method!r}")

    occupied_src = {i for i, _ in selected}
    occupied_tgt = {j for _, j in selected}
    stages = {"grow-diag": [], "final-forward": [], "final-reverse": []}

    def add(edge, stage):
        i, j = edge
        selected.add(edge)
        occupied_src.add(i)
        occupied_tgt.add(j)
        stages[stage].append(edge)

    # Scan candidate positions in source-major order, as in fast_align's atools.
    candidates = sorted(f ^ r)
    while True:
        previous_size = len(selected)
        for i, j in candidates:
            if i in occupied_src and j in occupied_tgt:
                continue
            if any((i + dx, j + dy) in selected for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                   if dx or dy):
                add((i, j), "grow-diag")
        if len(selected) == previous_size:
            break
    for stage, direction in (("final-forward", f), ("final-reverse", r)):
        for i, j in sorted(direction):
            if i not in occupied_src or j not in occupied_tgt:
                add((i, j), stage)
    return sorted(selected), stages
