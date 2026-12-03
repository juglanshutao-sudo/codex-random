"""Compare the V1 pending-stack scanner and V3 leaf index; print raw JSON."""
import hashlib
import json
import platform
import random
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from layout import LayoutPlan, _render, parse, render
from oracle import enumerate_layouts
from scan_reference import scan_group
from verify import gen, group, sample, tagged


def timed(fn, repeats=3):
    times = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        fn()
        times.append(round((time.perf_counter_ns()-start)/1e6, 4))
    return times


def run():
    rng = random.Random(733)
    digest = hashlib.sha256()
    cases = 0
    for serial in range(220):
        raw = group(gen(rng, 6))
        doc = parse(raw)
        plan = LayoutPlan(doc)
        for width in (1, 2, 3, 5, 9, 12, 25, 60):
            before = _render(doc, width, scan_group)
            after = render(plan, width)
            assert before == after, (serial, width)
            digest.update(json.dumps(after,sort_keys=True).encode())
            cases += 1

    metrics = []
    # A long line of adjacent groups with no intervening separator. Each
    # group's viable first line extends to the last token. At n-1 it fails
    # there; at n every attempt reaches the end of the same suffix.
    for n in (64, 128, 256, 512, 1024):
        tree = dict(op="concat", items=[dict(op="group",id=f"g{i}",doc=dict(op="text",s="x"))
                                        for i in range(n)])
        doc = parse(tree)
        plan = LayoutPlan(doc)
        for width in (n-1,n):
            ref = lambda: _render(doc, width, scan_group)
            current = lambda: render(plan, width)
            assert ref() == current()
            scanned = 0

            def profile(frame, event, arg):
                nonlocal scanned
                if event == "call" and frame.f_code.co_name == "flat_text":
                    scanned += 1

            # Only the reference at n=64/128 is profiled. Subtract the n
            # successful text emissions from calls made inside the scan.
            visits = None
            if n <= 128:
                sys.setprofile(profile)
                try:
                    ref()
                finally:
                    sys.setprofile(None)
                visits = scanned - n
                assert visits == n*(n+1)//2
            metrics.append(dict(groups=n, width=width, scanner_atom_reads_profiled=visits,
                                scanner_ms=timed(ref), indexed_render_ms=timed(current),
                                build_and_render_ms=timed(lambda: render(doc,width))))
    # A cost-based comparison over all legal alternatives of a real call.
    raw = sample("report-call")
    variants = enumerate_layouts(tagged(raw))
    plan = LayoutPlan(parse(raw))
    cost_results = []
    for width in (25,48,49,53,54,60):
        chosen = render(plan,width)["text"].split("\n")

        def cost(lines):
            return (sum(max(0,len(s)-width) for s in lines),len(lines))

        values = [(cost(lines),lines) for lines, events in variants]
        best, best_lines = min(values,key=lambda item:item[0])
        alt, alt_lines = max(values,key=lambda item:item[0])
        cost_results.append(dict(width=width, greedy=cost(chosen), best=best, other=alt,
                                 best_text="\n".join(best_lines), other_text="\n".join(alt_lines)))

    # Small-input negative control includes the one-time index construction.
    tiny = parse(sample("closing-suffix"))
    loops = 500
    small = dict(renders_per_trial=loops,
                 scanner_ms=timed(lambda:[_render(tiny,6,scan_group) for _ in range(loops)]),
                 cold_index_ms=timed(lambda:[render(tiny,6) for _ in range(loops)]))
    print(json.dumps(dict(python=platform.python_version(),system=platform.system(),
                          seed=733,full_witness_comparisons=cases,sha256=digest.hexdigest(),
                          repeats=3,unit="milliseconds",scaling=metrics,
                          tiny_input=small,real_call_legal_choices=len(variants),
                          cost_order=["sum_excess_columns","line_count"],real_call=cost_results),indent=2))


if __name__=="__main__":
    run()
