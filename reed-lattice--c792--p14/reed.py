"""Reed Lattice • train, inspect and correct a unigram word segmenter."""
import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import heapq
import json
import math
import os
from pathlib import Path
import tempfile

from review import boundary_shares, render_queue, review_queue

FORMAT = "reed-unigram-1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + "\n").encode("utf-8")


def save(path, obj):
    """Publish a complete immutable artifact, permitting identical retries."""
    data = encoded(obj)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            temp.unlink()
            raise
    try:
        try:
            os.link(temp, path)
        except FileExistsError:
            if path.read_bytes() != data:
                raise ValueError(f"{path} already holds different data; choose a new output path")
    finally:
        temp.unlink()


def token(value):
    return isinstance(value, str) and bool(value) and not any(c.isspace() for c in value)


def check_event(event):
    if not isinstance(event, dict) or set(event) != {"id", "text", "tokens", "copies"}:
        raise ValueError("invalid correction record")
    if not token(event["id"]) or not token(event["text"]):
        raise ValueError("event ID and source must be nonempty and unspaced")
    words = event["tokens"]
    if not isinstance(words, list) or not all(token(w) for w in words) or "".join(words) != event["text"]:
        raise ValueError("accepted tokens must reconstruct the exact source spelling")
    if type(event["copies"]) is not int or not 1 <= event["copies"] <= 1000000:
        raise ValueError("copies must be an integer between 1 and 1000000")


def read_model(path):
    model = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(model, dict) or model.get("format") != FORMAT:
        raise ValueError("unsupported model format")
    counts = model.get("base_counts")
    if not isinstance(counts, dict) or not counts or not all(
        token(w) and type(n) is int and n > 0 for w, n in counts.items()
    ):
        raise ValueError("invalid training counts")
    source = model.get("corpus_sha256")
    if not isinstance(source, str) or len(source) != 64 or any(c not in "0123456789abcdef" for c in source):
        raise ValueError("invalid corpus digest")
    if not isinstance(model.get("corrections"), list):
        raise ValueError("missing correction history")
    seen = set()
    for event in model["corrections"]:
        check_event(event)
        if event["id"] in seen:
            raise ValueError("duplicate correction ID in model")
        seen.add(event["id"])
    return model


def train(path, replay=None):
    raw = path.read_bytes()
    counts = Counter(raw.decode("utf-8").split())
    if not counts:
        raise ValueError("training corpus contains no tokens")
    model = {"format": FORMAT, "corpus_sha256": digest(raw), "base_counts": dict(counts), "corrections": []}
    if replay is not None:
        previous = read_model(replay)
        if (previous["corpus_sha256"], previous["base_counts"]) != (model["corpus_sha256"], model["base_counts"]):
            raise ValueError("replay requires the same base corpus")
        model["corrections"] = previous["corrections"]
    return model


def apply(model, event):
    check_event(event)
    for previous in model["corrections"]:
        if previous["id"] == event["id"]:
            if previous != event:
                raise ValueError("this correction ID already identifies a different event")
            return model
    return {**model, "corrections": [*model["corrections"], event]}


@dataclass(frozen=True)
class Edge:
    end: int
    word: str
    count: int
    log_weight: float


def logsum(values):
    pivot = max(values)
    return pivot + math.log(sum(math.exp(v - pivot) for v in values))


class Decoder:
    def __init__(self, model):
        self.identity = {"sha256": digest(encoded(model)), "base_corpus_sha256": model["corpus_sha256"],
                         "corrections": len(model["corrections"])}
        self.counts = Counter(model["base_counts"])
        for event in model["corrections"]:
            for w in event["tokens"]:
                self.counts[w] += event["copies"]
        self.denom = sum(self.counts.values()) + 1
        self.trie = {}
        for w in self.counts:
            node = self.trie
            for c in w:
                node = node.setdefault(c, {})
            node[None] = (w, math.log(self.counts[w] / self.denom))
        self.fallback_log_weight = math.log(1 / self.denom)

    def edges(self, text, start):
        node = self.trie
        choices = []
        for i in range(start, len(text)):
            node = node.get(text[i])
            if node is None:
                break
            if None in node:
                word, score = node[None]
                choices.append(Edge(i + 1, word, self.counts[word], score))
        if text[start] not in self.counts:
            choices.insert(0, Edge(start + 1, text[start], 0, self.fallback_log_weight))
        return choices

    def inspect(self, text, k, include_boundaries=False):
        if not token(text):
            raise ValueError("inspection requires one nonempty unspaced string")
        if not 1 <= k <= 100:
            raise ValueError("k must be from 1 to 100")
        n = len(text)
        # Each entry holds (score, first edge, rank of remaining suffix).
        paths = [[] for _ in range(n + 1)]
        paths[n] = [(0.0, None, 0)]
        partition = [0.0] * (n + 1)
        for i in reversed(range(n)):
            edges = self.edges(text, i)
            partition[i] = logsum([e.log_weight + partition[e.end] for e in edges])
            candidates = ((e.log_weight + tail[0], e, j) for e in edges
                          for j, tail in enumerate(paths[e.end]))
            paths[i] = heapq.nsmallest(k, candidates,
                                       key=lambda row: (-row[0], row[1].end, row[2]))
        output = []
        for rank, (score, _, _) in enumerate(paths[0]):
            pos, suffix_rank = 0, rank
            tokens = []
            while pos < n:
                _, e, suffix_rank = paths[pos][suffix_rank]
                tokens.append({"token": e.word, "start": pos, "end": e.end, "count": e.count,
                               "kind": "lexical" if e.count else "unknown-char", "log_weight": e.log_weight})
                pos = e.end
            output.append({"rank": rank + 1, "score": score,
                           "model_share": min(1., math.exp(score - partition[0])), "tokens": tokens})
        mass = min(1., sum(p["model_share"] for p in output))
        result = {"text": text, "denominator": self.denom, "paths": output,
                "log_partition": partition[0], "unlisted_model_share": 1. - mass,
                "uncertainty": "Shares normalize over every legal split under this unigram model. Human correctness is uncalibrated."}

        if include_boundaries:
            result["boundaries"] = boundary_shares(self, text, partition)
        return result

    def greedy(self, text):
        pos = 0
        words = []
        while pos < len(text):
            e = self.edges(text, pos)[-1]
            words.append(e.word)
            pos = e.end
        return words


def boundaries(words):
    ends = set()
    pos = 0
    for word in words[:-1]:
        pos += len(word)
        ends.add(pos)
    return ends


def evaluate(decoder, heldout, k):
    raw = heldout.read_bytes()
    totals = {key: Counter() for key in ("unigram", "longest_match")}
    rows = hits = tokens = oov = 0
    errors = []
    for line_num, line in enumerate(raw.decode("utf-8").splitlines(), start=1):
        gold = line.split()
        if not gold:
            continue
        rows += 1
        tokens += len(gold)
        oov += sum(word not in decoder.counts for word in gold)
        text = "".join(gold)
        actual = boundaries(gold)
        paths = decoder.inspect(text, k)["paths"]
        alternatives = [[e["token"] for e in p["tokens"]] for p in paths]
        hits += gold in alternatives
        for name, words in (("unigram", alternatives[0]), ("longest_match", decoder.greedy(text))):
            observed = boundaries(words)
            totals[name].update(tp=len(actual & observed), fp=len(observed - actual),
                                fn=len(actual - observed), exact=int(observed == actual))
        if alternatives[0] != gold and len(errors) < 5:
            errors.append({"line": line_num, "gold": gold, "predicted": alternatives[0]})
    if not rows:
        raise ValueError("evaluation corpus contains no nonempty lines")
    metrics = {}
    for name, scores in totals.items():
        tp, fp, fn = (scores[x] for x in ("tp", "fp", "fn"))
        metrics[name] = dict(scores, precision=tp/(tp+fp) if tp+fp else None,
                      recall=tp/(tp+fn) if tp+fn else None,
                      boundary_f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,
                      exact_rate=scores["exact"]/rows)
    return {"model": decoder.identity, "heldout_sha256": digest(raw), "lines": rows, "gold_tokens": tokens,
            "oov_tokens": oov, "k": k, "gold_in_top_k": hits, "metrics": metrics, "errors": errors}


def render(result):
    print(f"Input  {result['text']}     Count denominator  {result['denominator']}")
    for p in result["paths"]:
        print(f"\n{p['rank']:>2}. {' '.join(t['token'] for t in p['tokens'])}    log score {p['score']:.5f}    share {p['model_share']:.3%}")
        for t in p["tokens"]:
            print(f"    [{t['start']},{t['end']})  {t['token']!r:<18} {t['kind']:<13} count {t['count']:>5}   {t['log_weight']:+.5f}")
    print(f"\nRemaining model share  {result['unlisted_model_share']:.3%}")
    print(result["uncertainty"])
    if "boundaries" in result:
        print("\n  offset   cut share   entropy (bits)")
        for cut in result["boundaries"]:
            print(f"{cut['offset']:>8}   {cut['cut_share']:>8.3%}   {cut['entropy_bits']:>7.4f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("train", help="count whitespace-delimited training tokens")
    p.add_argument("corpus", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--replay-from", type=Path, help="apply saved corrections to a fresh count of the same corpus")
    p = sub.add_parser("inspect", help="rank possible splits and inspect their evidence")
    p.add_argument("model", type=Path)
    p.add_argument("text")
    p.add_argument("-k", type=int, default=3)
    p.add_argument("--json", action="store_true")
    p.add_argument("--boundaries", action="store_true", help="show exact model shares for every internal cut")
    p = sub.add_parser("review", help="prioritize spellings by their most disputed boundary")
    p.add_argument("model", type=Path)
    p.add_argument("input", type=Path, help="UTF-8 file with one unspaced spelling per line")
    p.add_argument("--limit", type=int, default=25)
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("correct", help="record an accepted split in a new model artifact")
    p.add_argument("model", type=Path)
    p.add_argument("text")
    p.add_argument("accepted", help="space-delimited words, quoted as one argument")
    p.add_argument("--id", required=True, help="unique stable identifier for this correction")
    p.add_argument("--copies", type=int, default=1)
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("evaluate", help="measure top-k coverage and boundary quality")
    p.add_argument("model", type=Path)
    p.add_argument("heldout", type=Path)
    p.add_argument("-k", type=int, default=3)
    args = parser.parse_args()
    try:
        if args.command == "train":
            model = train(args.corpus, args.replay_from)
            save(args.out, model)
            print(f"{args.out}  {sum(model['base_counts'].values())} base observations  {len(model['corrections'])} corrections")
        elif args.command == "correct":
            model = apply(read_model(args.model), {"text": args.text, "tokens": args.accepted.split(),
                          "id": args.id, "copies": args.copies})
            save(args.out, model)
            print(f"{args.out}  {len(model['corrections'])} corrections")
        elif args.command == "inspect":
            result = Decoder(read_model(args.model)).inspect(args.text, args.k, args.boundaries)
            if args.json:
                print(encoded(result).decode(), end="")
            else:
                render(result)
        elif args.command == "review":
            result = review_queue(Decoder(read_model(args.model)), args.input, args.limit)
            if args.json:
                print(encoded(result).decode(), end="")
            else:
                render_queue(result)
        else:
            print(encoded(evaluate(Decoder(read_model(args.model)), args.heldout, args.k)).decode(), end="")
    except (OSError, ValueError) as error:
        parser.exit(2, f"reed: {error}\n")


if __name__ == "__main__":
    main()
