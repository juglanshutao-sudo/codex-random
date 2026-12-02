"""Paired, un-tuned test phrases. Writes JSON to stdout for review and reproduction."""
from collections import Counter
import json
import sys
from pathlib import Path
import numpy as np

from ctc import collapse
from ledger import decode, letters, load_model, spans
from tones import LABELS, synthesize


def edit_events(ref, hyp):
    """Minimum unit-cost edits. Break ties in order match/substitution, deletion, insertion."""
    cost = np.zeros((len(ref)+1, len(hyp)+1), dtype=int)
    cost[:,0], cost[0] = np.arange(len(ref)+1), np.arange(len(hyp)+1)
    for i, a in enumerate(ref, 1):
        for j, b in enumerate(hyp, 1):
            cost[i,j] = min(cost[i-1,j-1]+(a != b), cost[i-1,j]+1, cost[i,j-1]+1)
    i, j = len(ref), len(hyp)
    errors = []
    while i or j:
        if i and j and cost[i,j] == cost[i-1,j-1] + (ref[i-1] != hyp[j-1]):
            if ref[i-1] != hyp[j-1]:
                errors.append(f"{ref[i-1]}>{hyp[j-1]}")
            i, j = i-1, j-1
        elif i and cost[i,j] == cost[i-1,j]+1:
            errors.append(f"{ref[i-1]}>-")
            i -= 1
        else:
            errors.append(f"->{hyp[j-1]}")
            j -= 1
    return errors[::-1]


def run(model_path, count=40):
    model, digest = load_model(model_path)
    rng = np.random.default_rng(490012)
    phrases = [(str("".join(rng.choice(LABELS[1:], size=int(rng.integers(3,10))))),
                1914000+i) for i in range(count)]
    groups = {}
    for group, cents, noise in [("nominal",25,.045),("detuned",165,.045),("noisy",25,.20)]:
        confusion = np.zeros((6,6), dtype=int)
        edits = Counter()
        edge_errors = []
        trials = []
        for ref, seed in phrases:
            signal, truth = synthesize(ref, seed, cents=cents, noise=noise)
            # Match the quantization in write_wave/read_wave.
            pcm = np.rint(signal * 32767).astype("<i2").astype(float) / 32768
            report, matrix, _, _ = decode(model, pcm, 24, 3)
            greedy = matrix.argmax(axis=1)
            np.add.at(confusion, (truth, greedy), 1)
            candidates = [row["notes"] for row in report["candidates"]]
            events = edit_events(ref, candidates[0])
            edits.update(events)
            if candidates[0] == ref:
                actual = [r for r in report["alignment"] if r["label"] != "_"]
                known = [r for r in spans(truth,len(signal)) if r["label"] != "_"]
                for a,k in zip(actual, known, strict=True):
                    for key in ("start_frame","end_frame"):
                        edge_errors.append(abs(a[key]-k[key])*20)
            trials.append(dict(seed=seed, reference=ref, top3=candidates, greedy=letters(collapse(greedy)),
                               edits=events, status=report["status"], reasons=report["reasons"]))
        n_tokens = sum(len(t["reference"]) for t in trials)
        accepted = [t for t in trials if t["status"] == "decoded"]
        groups[group] = dict(cents=cents, noise_sd=noise, phrases=count, reference_notes=n_tokens,
                             frame_confusion=confusion.tolist(), frame_accuracy=float(confusion.trace()/confusion.sum()),
                             exact=sum(t["reference"]==t["top3"][0] for t in trials),
                             greedy_exact=sum(t["reference"]==t["greedy"] for t in trials),
                             top3_hits=sum(t["reference"] in t["top3"] for t in trials),
                             decoded=len(accepted), wrong_among_decoded=sum(bool(t["edits"]) for t in accepted),
                             token_errors=dict(edits.most_common()), note_error_rate=sum(edits.values())/n_tokens,
                             exact_phrase_boundary_count=len(edge_errors),
                             exact_phrase_mean_abs_boundary_ms=float(np.mean(edge_errors)) if edge_errors else None,
                             trials=trials)
    return dict(model_sha256=digest, label_order=list(LABELS), confusion_axes="rows truth, columns predicted",
                score_seed=490012, first_audio_seed=1914000, beam=24, groups=groups)


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"examples/frame-model.json"
    print(json.dumps(run(path), ensure_ascii=False, indent=2, allow_nan=False))
