"""Editorial triage fitted on separate labeled gaps; all scores are local to one model."""
import math
from bisect import bisect_left

from model import ORDER

FORMAT = "lacuna-type/review-policy-v1"


def seam(direction, context, edge, reverse=False):
    """Longest adjacent training context that actually continued with the proposed edge."""
    for size in range(min(ORDER, len(context)), 0, -1):
        key = context[-size:]
        hits = direction.table.get(key, {}).get(edge, 0)
        if hits:
            return {"context": key[::-1] if reverse else key, "edge": edge, "count": hits}
    return {"context": "", "edge": edge, "count": 0}


def evidence(model, left, right, candidates):
    first = candidates[0]["text"]
    margin = None
    if len(candidates) > 1:
        margin = round(abs(candidates[1]["delta_log"]) / len(first), 6)
    return {"margin_per_char": margin,
            "left_seam": seam(model.forward, left, first[0]),
            "right_seam": seam(model.reverse, right[::-1], first[-1], reverse=True)}


def disposition(signal, threshold):
    if threshold is None:
        return "inspect", "no_calibrated_threshold"
    margin = signal["margin_per_char"]
    if margin is None:
        return "inspect", "no_runner_up"
    if not (signal["left_seam"]["count"] or signal["right_seam"]["count"]):
        return "inspect", "no_observed_seam"
    if margin < threshold:
        return "inspect", "close_candidates"
    return "suggest", "threshold_met"


def measure(threshold, total, n, correct):
    return {"threshold": threshold, "cases": total, "suggested": n, "inspect": total-n,
            "correct": correct, "errors": n-correct, "coverage": round(n/total, 5),
            "selective_accuracy": round(correct/n, 5) if n else None}


def metrics(rows, threshold):
    retained = [r for r in rows if disposition(r["signal"], threshold)[0] == "suggest"]
    correct = sum(r["two_sided"]["rank"] == 1 for r in retained)
    return measure(threshold, len(rows), len(retained), correct)


def calibrate(rows, model_hash, source_hash, line_hashes, target_accuracy, min_support):
    if not math.isfinite(target_accuracy) or not 0 < target_accuracy <= 1:
        raise ValueError("target accuracy must be in (0, 1]")
    if min_support < 1:
        raise ValueError("minimum support must be at least one labeled gap")
    margins = sorted({0.0} | {r["signal"]["margin_per_char"] for r in rows
                             if r["signal"]["margin_per_char"] is not None})
    # Sort eligible examples once. Binary search finds each accepted suffix;
    # prefix sums account for ties and keep a full curve practical on larger samples.
    eligible = sorted((r["signal"]["margin_per_char"], r["two_sided"]["rank"] == 1)
                      for r in rows if disposition(r["signal"], 0.0)[0] == "suggest")
    scores = [margin for margin, _ in eligible]
    correct_prefix = [0]
    for _, is_correct in eligible:
        correct_prefix.append(correct_prefix[-1] + is_correct)
    curve = []
    for level in margins:
        start = bisect_left(scores, level)
        curve.append(measure(level, len(rows), len(scores)-start, correct_prefix[-1]-correct_prefix[start]))
    valid = [point for point in curve if point["suggested"] >= min_support
             and point["correct"] / point["suggested"] >= target_accuracy]
    best = min(valid, key=lambda point: (-point["suggested"], point["threshold"])) if valid else None
    level = best["threshold"] if best else None
    return {"format": FORMAT, "model_sha256": model_hash, "calibration_sha256": source_hash,
            "calibration_line_hashes": sorted(line_hashes), "target_accuracy": target_accuracy,
            "min_support": min_support, "threshold": level, "calibration_metrics": metrics(rows, level),
            "curve": curve, "cases": rows}


def validate(policy, model_hash):
    if policy["format"] != FORMAT or policy["model_sha256"] != model_hash:
        raise ValueError("review policy requires the model file used for calibration")
    threshold = policy["threshold"]
    if threshold is not None and (not math.isfinite(threshold) or threshold < 0):
        raise ValueError("invalid policy threshold")


def mark(signal, policy):
    action, reason = disposition(signal, policy["threshold"])
    return {"action": action, "reason": reason, "threshold": policy["threshold"], **signal}
