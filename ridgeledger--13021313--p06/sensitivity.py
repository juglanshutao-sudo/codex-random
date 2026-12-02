"""Attribute the change between two ledgers to point intervals within each run."""
from decimal import Decimal
from itertools import pairwise

ZERO = Decimal(0)


def swing_points(turns):
    return {turn[key] for turn in turns for key in ("from_point", "to_point")}


def interval_totals(turns, boundaries):
    """Each boundary is a shared swing point or physical endpoint of the run."""
    cursor = 0
    for left, right in pairwise(boundaries):
        gain = loss = ZERO
        while cursor < len(turns) and turns[cursor]["to_point"] <= right:
            delta = turns[cursor]["delta_m"]
            if delta > 0:
                gain += delta
            else:
                loss -= delta
            cursor += 1
        yield left, right, gain, loss


def differences(base_gain, base_loss, gain, loss):
    return {
        "base_gain_m": base_gain, "base_loss_m": base_loss, "gain_m": gain, "loss_m": loss,
        "gain_change_m": None if gain is None else gain - base_gain,
        "loss_change_m": None if loss is None else loss - base_loss,
    }


def compare_ledgers(base, other):
    spans = []
    for old_seg, new_seg in zip(base["segments"], other["segments"]):
        for old_run, new_run in zip(old_seg["runs"], new_seg["runs"]):
            old = old_run["turns"]
            new = new_run["turns"]
            common = swing_points(old) & swing_points(new)
            boundaries = sorted(common | {old_run["from_point"], old_run["to_point"]})
            for (a, b, old_gain, old_loss), (_, _, gain, loss) in zip(
                interval_totals(old, boundaries), interval_totals(new, boundaries)
            ):
                if (old_gain, old_loss) != (gain, loss):
                    spans.append({
                        "track": old_seg["track"], "segment": old_seg["segment"],
                        "run": old_run["run"], "from_point": a, "to_point": b,
                        **differences(old_gain, old_loss, gain, loss),
                    })
    spans.sort(key=lambda s: abs(s["gain_change_m"]) + abs(s["loss_change_m"]), reverse=True)
    b, o = base["summary"], other["summary"]
    return {
        "threshold_m": other["threshold_m"],
        **differences(b["filtered_gain_m"], b["filtered_loss_m"], o["filtered_gain_m"], o["filtered_loss_m"]),
        "changed_spans": spans,
    }
