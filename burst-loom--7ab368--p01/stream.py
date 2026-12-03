"""Phase census of two bursts in a stream of independently protected blocks."""
import json
from collections import defaultdict
from pathlib import Path

from loom import Code, LAYOUTS, integer
from study import tally, table


def run(groups, depth, width, distance, out):
    integer(groups, "groups", 1, 64)
    integer(depth, "depth", 1, 64)
    period = groups * (depth + 1)
    integer(width, "width", 1, period)
    integer(distance, "distance", width, 10**9)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    raw, totals = [], []
    for layout in LAYOUTS:
        code = Code.build(groups, depth, layout)
        counts = defaultdict(list)
        for phase in range(period):
            local = defaultdict(list)
            for start in (phase, phase + distance):
                for slot in range(start, start + width):
                    frame, offset = divmod(slot, period)
                    local[frame].append(offset)
            residual = 0
            for frame, mask in local.items():
                # Distinct, deterministic payloads exercise the block boundary.
                source = bytes((29 * i + 47 * frame) % 256 for i in range(len(code.order)))
                residual += tally(code, code.encode(source), source, mask)
            region = "within" if len(local) == 1 else "across"
            raw.append((layout, phase, len(local), region, residual))
            counts[region].append(residual)
            counts["all"].append(residual)
        for region in ("within", "across", "all"):
            values = counts[region]
            totals.append((layout, region, len(values), sum(v > 0 for v in values), sum(values)))
    table(out/"stream-phases.csv", ("layout", "phase", "hit_frames", "region", "unknown"), raw)
    table(out/"stream-summary.csv", ("layout", "region", "phases", "failed", "unknown_sum"), totals)
    design = dict(groups=groups, depth=depth, width=width, distance=distance, period=period)
    (out/"stream-design.json").write_text(json.dumps(design, indent=2)+"\n")
    return totals
