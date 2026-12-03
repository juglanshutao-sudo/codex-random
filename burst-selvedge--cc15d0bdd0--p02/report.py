"""Summarize the checked-in experiment or any matching scan directory."""
import argparse
import csv
import json
from pathlib import Path


from collections import Counter
from burst import FRAME, SYMBOLS, WORD

BAD = frozenset("MSX")


def read_table(path, columns):
    with path.open(newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None or sorted(reader.fieldnames) != sorted(columns):
            raise ValueError(f"{path.name}: unexpected columns")
        records = {}
        for number, record in enumerate(reader, start=2):
            try:
                if None in record or None in record.values():
                    raise ValueError("wrong field count")
                row = {k: v if k == "outcomes_in_start_order" else int(v)
                       for k, v in record.items()}
            except ValueError as exc:
                raise ValueError(f"{path.name} line {number}: {exc}") from exc
            key = row["depth"], row["width"]
            if key in records:
                raise ValueError(f"{path.name}: duplicate depth={key[0]} width={key[1]}")
            records[key] = row
    return records


def read_run(path):
    manifest = json.loads((path / "run.json").read_text())
    if not isinstance(manifest, dict):
        raise ValueError("run.json: expected a manifest object")
    payload, depths = manifest.get("payload"), manifest.get("depths")
    if not isinstance(payload, str) or not payload or any(c not in "0123456789abcdefABCDEF" for c in payload):
        raise ValueError("run.json: expected a hexadecimal payload")
    if (not isinstance(depths, list) or not depths
            or any(type(d) is not int or d < 1 or len(payload) % d for d in depths)
            or len(set(depths)) != len(depths)):
        raise ValueError("run.json: invalid depths")
    if manifest.get("outcomes") != dict(zip(SYMBOLS, FRAME)):
        raise ValueError("run.json: outcome legend does not match the scan format")
    if manifest.get("model") != "one contiguous run of flipped bits, within frame":
        raise ValueError("run.json: unrecognized channel model")
    bits = len(payload) * 8
    word_fields = [f"word_{state}" for state in WORD]
    counts = read_table(path / "counts.csv", ["depth", "width", "starts", *FRAME, "accepted_bad", *word_fields])
    raw = read_table(path / "starts.csv", ["depth", "width", "outcomes_in_start_order"])
    keys = {(d, w) for d in depths for w in range(1, bits+1)}
    for name, table in (("counts.csv", counts), ("starts.csv", raw)):
        differences = keys.symmetric_difference(table)
        if differences:
            d, w = min(differences)
            issue = "missing" if (d, w) in keys else "unexpected"
            raise ValueError(f"{name}: {issue} depth={d} width={w}")
    rows, maps = [], {}
    for key in sorted(keys):
        d, w = key
        row = counts[key]
        outcomes = raw[key]["outcomes_in_start_order"]
        starts = bits - w + 1
        where = f"depth={d} width={w}"
        if row["starts"] != starts or len(outcomes) != starts:
            raise ValueError(f"{where}: invalid start count; expected {starts}")
        hist = Counter(outcomes)
        if set(hist).difference(SYMBOLS):
            raise ValueError(f"{where}: invalid outcome symbol")
        for symbol, frame in zip(SYMBOLS, FRAME):
            if row[frame] != hist[symbol]:
                raise ValueError(f"{where}: {frame} disagrees with per-start outcomes")
        if row["accepted_bad"] != sum(hist[x] for x in BAD):
            raise ValueError(f"{where}: accepted_bad disagrees with per-start outcomes")
        if min(row[k] for k in word_fields) < 0 or sum(row[k] for k in word_fields) != starts * len(payload):
            raise ValueError(f"{where}: invalid word totals")
        rows.append(row)
        maps[key] = outcomes
    if type(manifest.get("trials")) is not int or manifest["trials"] != sum(row["starts"] for row in rows):
        raise ValueError("run.json: trials disagrees with complete scan")
    return manifest, rows, maps


def fractions(row):
    n = row["starts"]
    bad = row["accepted_bad"]
    accepted = n - row["rejected"]
    conditional = f"{bad}/{accepted}" if accepted else "n/a (no deliveries)"
    return (f"D={row['depth']} recovered={row['recovered']}/{n} rejected={row['rejected']}/{n} "
            f"bad={bad}/{n} bad_given_delivered={conditional}")


def movements(before, after):
    increases = [i for i, (x, y) in enumerate(zip(before, after)) if x not in BAD and y in BAD]
    decreases = [i for i, (x, y) in enumerate(zip(before, after)) if x in BAD and y not in BAD]
    for label, starts in (("new bad", increases), ("avoided bad", decreases)):
        witness = "none"
        if starts:
            i = starts[0]
            witness = f"start={i} {before[i]}->{after[i]}"
        print(f"    {label}={len(starts)}; first witness: {witness}")


def summarize(manifest, rows, maps, width=None):
    depths = sorted(manifest["depths"])
    lookup = {(r["depth"], r["width"]): r for r in rows}
    bits = 8 * len(manifest["payload"])
    if width is not None and not 1 <= width <= bits:
        raise ValueError(f"requested width must be between 1 and {bits}")
    print(f"Frame: {bits} wire bits. Enumerated trials: {manifest['trials']}")
    print("Depth  Guaranteed prefix   First failure (width, start)")
    for depth in depths:
        first = next((w for w in range(1, bits+1)
                      if lookup[depth, w]["starts"] != lookup[depth, w]["recovered"]), None)
        start = next((i for i, x in enumerate(maps[depth, first]) if x != "G"), None) if first else None
        print(f"{depth:5}  {(first-1 if first else bits):17}   {(first, start)}")
    print("\nFirst increase in bad delivery for each adjacent selected depth pair")
    if len(depths) == 1:
        print("Only one depth selected; no pair to compare.")
    for small, large in zip(depths, depths[1:]):
        for w in range(1, bits+1):
            a, b = lookup[small, w], lookup[large, w]
            if b["accepted_bad"] <= a["accepted_bad"]:
                continue
            print(f"{small} -> {large} at width {w}")
            print("   ", fractions(a))
            print("   ", fractions(b))
            movements(maps[small, w], maps[large, w])
            break
        else:
            print(f"{small} -> {large}: none")
    if width is not None:
        print(f"\nAll outcomes at width {width}")
        for d in depths:
            print("   ", fractions(lookup[d, width]))


def plot(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    depths = sorted({row["depth"] for row in rows})
    bits = max(r["width"] for r in rows)
    fig, axes = plt.subplots(2, 1, figsize=(9, 6), layout="constrained")
    for ax, limit in zip(axes, (bits, min(32, bits))):
        for d in depths:
            entries = [r for r in rows if r["depth"] == d and r["width"] <= limit]
            ax.plot([r["width"] for r in entries], [r["accepted_bad"]/r["starts"] for r in entries],
                    lw=1.5, label=f"D={d}", marker="." if limit <= 32 else None)
        ax.set_xlim(1, limit)
        ax.set_ylim(-0.02, 1.03)
        ax.set_ylabel("Bad deliveries / all starts")
        ax.set_xlabel("Solid burst width (bits)")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=0.22)
    axes[0].set_title(f"Full {bits}-bit frame", loc="left", fontweight="bold")
    axes[0].legend(ncol=min(5, len(depths)), fontsize=8, loc="upper left", framealpha=0.92)
    axes[1].set_title(f"Short bursts, widths 1–{min(32,bits)}", loc="left", fontweight="bold")
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--plot", type=Path, help="optional PNG path; needs matplotlib")
    parser.add_argument("--width", type=int, help="also show outcome rates at this width")
    args = parser.parse_args()
    try:
        meta, rows, starts = read_run(args.directory)
        summarize(meta, rows, starts, args.width)
        if args.plot:
            plot(rows, args.plot)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
