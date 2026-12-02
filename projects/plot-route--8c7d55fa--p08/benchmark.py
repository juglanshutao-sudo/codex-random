"""Fixed-case distance comparison. Output values are millimetres, no timings."""
import random
from statistics import mean

from planner import measure, read_job, seed_route, solve


def job_for(seed, sizes):
    rng = random.Random(seed)
    layers = []
    for j, count in enumerate(sizes):
        strokes = []
        for i in range(count):
            x, y = rng.randint(10, 180), rng.randint(10, 130)
            stroke = {
                "id": f"p{j}-{i}", "locked": rng.random() < .35,
                "points": [[x, y], [x + rng.randint(-8, 8), y + rng.randint(-8, 8)]],
            }
            strokes.append(stroke)
        layers.append({"id": f"pen{j}", "strokes": strokes, "color": "#134344", "width_mm": 0.3})
    return read_job({"format": "plot-route/1", "title": f"seed {seed}", "page_mm": [200, 140],
                     "start_mm": [0, 0], "finish_mm": [0, 0] if seed % 2 else None, "layers": layers})


if __name__ == "__main__":
    print("case,strokes,baseline_mm,seed_mm,relocated_mm,exact_mm,gap_mm")
    gains, gaps = [], []
    for seed in range(20):
        job = job_for(seed, (7, 4))
        base = measure(job, [(i,False) for i in range(len(job.strokes))])
        start = measure(job, seed_route(job))
        end = measure(job, solve(job, "quick")[0])
        optimum = measure(job, solve(job, "exact")[0])
        print(f"s{seed},11,{base:.6f},{start:.6f},{end:.6f},{optimum:.6f},{end-optimum:.6f}")
        assert optimum <= end + 1e-7 and end <= start + 1e-7 and start <= base + 1e-7
        gains.append(start-end)
        gaps.append(end-optimum)
    print(f"summary,improved={sum(g > 1e-7 for g in gains)}/20,mean_gain={mean(gains):.6f},"
          f"exact_matches={sum(g < 1e-7 for g in gaps)}/20,max_gap={max(gaps):.6f}")
    job = job_for(20261202, (600, 400))
    base = measure(job, [(i,False) for i in range(len(job.strokes))])
    route, mode = solve(job)
    assert mode == "quick" and len(set(i for i, r in route)) == 1000
    assert all(not rev or not job.strokes[i].locked for i,rev in route)
    print(f"stress,1000,{base:.6f},,{measure(job, route):.6f},unmeasured,unmeasured")
