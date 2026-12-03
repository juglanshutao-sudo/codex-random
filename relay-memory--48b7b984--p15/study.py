"""Run the finite, preregistered grid and retain every case in replayable CSV rows."""
import argparse
import csv
import gzip
import io
from collections import Counter
from fractions import Fraction as Q
from itertools import combinations, product
from pathlib import Path
from relay import Relay, advance, baseline, bits, moment, push, replay, trace, write_csv, write_json

FIELDS = tuple(range(-1, 4))
PAIRS = tuple(combinations(range(3), 2))


def last_state(relays, state, a, b):
    for _, state, _, _ in advance(relays, state, a, b):
        pass
    return state


def distance(a, b):
    return sum(x != y for x, y in zip(a, b))


def table_cases():
    for count in range(1, len(PAIRS)+1):
        for group in combinations(range(len(PAIRS)), count):
            for scheme in ("equal","rank"):
                relays = tuple(Relay(str(i), *PAIRS[i], 1 if scheme=="equal" else i+1) for i in group)
                yield "".join(map(str,group)), scheme, relays


def grid_record(relays, history):
    state = (False,) * len(relays)
    stack = []
    previous = -1
    raw, compressed, errors, erased = [], [], [], []
    moment_errors = []
    for at in history:
        state = last_state(relays,state,previous,at)
        stack, drops = push(stack,at)
        other = replay(relays, stack)
        raw.append(bits(state))
        compressed.append(bits(other))
        errors.append(distance(state, other))
        erased.append(drops)
        moment_errors.append(abs(moment(relays,state)-baseline(relays,at)))
        previous = at
    # Both methods are extended independently; the replay re-compresses the probe.
    probe_bits, probe_replay, probe_errors = [], [], []
    for at in FIELDS:
        probe = last_state(relays,state,previous,at)
        probe_stack, _ = push(stack,at)
        mirror = replay(relays,probe_stack)
        probe_bits.append(bits(probe))
        probe_replay.append(bits(mirror))
        probe_errors.append(distance(probe, mirror))
    join = lambda xs: " ".join(map(str,xs))
    row = [join(history),join(raw),join(compressed),join(errors),join(erased),join(stack),
           join(probe_bits),join(probe_replay),join(probe_errors),join(moment_errors)]
    return row, errors, erased, probe_errors, moment_errors


def measure(directory):
    directory.mkdir(parents=True,exist_ok=True)
    stats = Counter()
    nested_rows, area_rows = [], []
    max_baseline = 0
    with (directory / "histories.csv.gz").open("wb") as packed:
        # Stable gzip bytes across reruns by omitting timestamp and original filename.
        with gzip.GzipFile(filename="",mode="wb",fileobj=packed,mtime=0) as gz:
            with io.TextIOWrapper(gz,encoding="utf-8",newline="") as stream:
                writer = csv.writer(stream,lineterminator="\n")
                writer.writerow(["pair_ids","weights","drive","raw_bits","compressed_bits",
                                 "hamming_each","erased_pairs_each","final_stack","probe_raw",
                                 "probe_compressed","probe_hamming","abs_baseline_errors"])
                for code,scheme,relays in table_cases():
                    for tail in product(FIELDS,repeat=4):
                        row, errors, drops, probes, m_errors = grid_record(relays,(-1,)+tail)
                        writer.writerow([code,scheme]+row)
                        stats["histories"] += 1
                        stats["prefix_comparisons"] += len(errors)
                        stats["prefix_mismatches"] += sum(d>0 for d in errors)
                        stats["probe_comparisons"] += len(probes)
                        stats["probe_mismatches"] += sum(d>0 for d in probes)
                        stats["paths_erasing_extrema"] += int(any(drops))
                        stats["baseline_nonzero_prefix_errors"] += sum(d>0 for d in m_errors)
                        max_baseline = max(max_baseline,*m_errors)
                    for low, inner_low, inner_high, high in combinations(FIELDS,4):
                        drive = [-1,high,low,inner_high,inner_low,inner_high,low,high]
                        end,_ = trace(relays,drive)
                        for i,j in [(3,5),(2,6),(1,7)]:
                            d = distance(end[i]["bits"],end[j]["bits"])
                            nested_rows.append(dict(pair_ids=code,weights=scheme,
                                drive=" ".join(map(str,drive)),start=i,end=j,
                                bits_before=end[i]["bits"],bits_after=end[j]["bits"],hamming=d))
                            stats["returns_checked"] += 1
                            stats["returns_failed"] += int(d>0)
                    for lo,hi in combinations(FIELDS,2):
                        drive = [-1,hi,lo,hi,lo]
                        end,_ = trace(relays,drive)
                        closed = end[2]["bits"] == end[4]["bits"]
                        area = abs(Q(end[4]["integral"])-Q(end[2]["integral"]))
                        active = [r for r in relays if lo <= r.beta and r.alpha <= hi]
                        theory = sum(2*r.weight*(r.alpha-r.beta) for r in active)
                        area_rows.append(dict(pair_ids=code,weights=scheme,low=lo,high=hi,
                            bits_at_low=end[2]["bits"],bits_at_high=end[3]["bits"],
                            bits_at_return=end[4]["bits"],double_switch_ids=" ".join(r.name for r in active),
                            measured=str(area),predicted=str(theory),state_closed=int(closed)))
                        stats["windows"] += 1
                        stats["windows_zero_area"] += int(area==0)
                        stats["windows_failed"] += int(not closed or area != theory)
    write_csv(directory / "returns.csv", nested_rows)
    write_csv(directory / "windows.csv", area_rows)
    summary=dict(seed=None,fields=FIELDS,pair_id_mapping=dict(enumerate(PAIRS)),**stats,
                 max_absolute_baseline_prefix_error=str(max_baseline))
    write_json(directory / "summary.json",summary)
    if any(stats[k] for k in ["prefix_mismatches","probe_mismatches","returns_failed","windows_failed"]):
        raise SystemExit("A preregistered comparison failed; inspect raw rows")
    if not (stats["windows_zero_area"] and stats["paths_erasing_extrema"] and max_baseline):
        raise SystemExit("Missing a preregistered witness")
    return summary


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    print(measure(parser.parse_args().output))
