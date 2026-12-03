"""Run, enumerate or audit the periodic Ising benchmark. See README.md."""
import argparse
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

TC = 2 / math.log1p(math.sqrt(2))
ROOT = Path(__file__).resolve().parent
COLUMNS = ["sum_E", "sum_E2", "sum_absM", "sum_M2", "neighbor_slots", "flipped_sites", "rng_words"]


def exact(L, temperature):
    """Independent state enumeration: count right/down edges once."""
    if not 2 <= L <= 4:
        raise ValueError("exact enumeration supports L=2,3,4")
    n = L * L
    bits = np.arange(2**n, dtype=np.uint32)[:, None] >> np.arange(n, dtype=np.uint32)
    spins = ((bits & 1).astype(np.int16) * 2 - 1).reshape(-1, L, L)
    energy = -(spins * (np.roll(spins, 1, axis=1) + np.roll(spins, 1, axis=2))).sum((1, 2))
    mag = abs(spins.sum((1, 2)))
    weights = np.exp(-(energy - energy.min()) / temperature)
    return dict(states=len(spins), energy=np.average(energy, weights=weights) / n,
                abs_m=np.average(mag, weights=weights) / n)


def compile_kernel(directory):
    cc = os.environ.get("CC", "cc")
    if not shutil.which(cc):
        raise ValueError(f"C compiler unavailable: {cc}. Set CC or install a C99 compiler.")
    exe = Path(directory) / "ising-kernel"
    subprocess.run([cc, "-std=c99", "-O3", "-Wall", "-Wextra", "-pedantic",
                    str(ROOT / "kernel.c"), "-lm", "-o", str(exe)], check=True)
    version = subprocess.check_output([cc, "--version"], text=True).splitlines()[0]
    return exe, version


def simulate(exe, L, T, method, seed, hot, warm, blocks, audit=False):
    # Fixed before sampling, also for custom temperature grids.
    stride = L*L if method == "metro" else (max(2, L*L//8) if T >= 3 else 2)
    if (warm + blocks) * stride >= 2**31:
        raise ValueError("chain too long for kernel visit stamps; lower blocks or lattice size")
    params = [L, T, int(method == "wolff"), seed, int(hot), warm, blocks, stride, int(audit)]
    run = subprocess.run([str(exe), *map(str, params)], capture_output=True, check=True)
    raw = np.frombuffer(run.stdout, dtype=np.int64).reshape(blocks, len(COLUMNS)).copy()
    warm_slots, warm_flips, warm_draws, warm_cpu, cpu = run.stderr.decode().split()
    return raw, dict(L=L, T=T, method=method, seed=seed, start="random" if hot else "ordered",
                     stride=stride, warm_blocks=warm, warm_slots=int(warm_slots),
                     warm_flips=int(warm_flips), warm_rng=int(warm_draws),
                     warm_cpu_seconds=float(warm_cpu), production_cpu_seconds=float(cpu))


def run(args):
    if args.out.exists():
        raise ValueError(f"destination exists: {args.out}. Choose a new output directory.")
    if not 2 <= args.seeds <= 100 or not 1 <= args.warm <= 100000:
        raise ValueError("seeds must be 2..100 and warm blocks 1..100000")
    if args.blocks < 512 or args.blocks > 1000000 or args.blocks % 512:
        raise ValueError("blocks must be a positive multiple of 512 up to 1000000")
    if any(L < 2 or L > 64 for L in args.sizes) or any(t <= 0 or not math.isfinite(t) for t in args.temperatures):
        raise ValueError("choose L=2..64 and finite positive temperatures")
    if len(set(args.sizes))!=len(args.sizes) or len(set(args.temperatures))!=len(args.temperatures):
        raise ValueError("duplicate sizes or temperatures")
    if args.seed < 0:
        raise ValueError("master seed must be nonnegative")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    records = []
    arrays = {}
    with tempfile.TemporaryDirectory(prefix=".ising-", dir=args.out.parent) as scratch:
        exe, compiler = compile_kernel(scratch)
        for L in args.sizes:
            for T in args.temperatures:
                for method_id, method in enumerate(("metro", "wolff")):
                    for i in range(args.seeds):
                        t_bits = int(np.float64(T).view(np.uint64))
                        seed = int(np.random.SeedSequence([args.seed, L, t_bits, method_id, i])
                                   .generate_state(1, dtype=np.uint64)[0])
                        raw, rec = simulate(exe, L, T, method, seed, i % 2, args.warm, args.blocks)
                        key = f"chain{len(records):03d}"
                        # Contiguous integer columns compress more effectively.
                        arrays[key] = np.ascontiguousarray(raw.T)
                        records.append(dict(key=key, replicate=i, **rec))
                print(f"L={L} T={T:.6f}  {2*args.seeds} chains", file=sys.stderr, flush=True)
        tmp = Path(scratch) / "study"
        tmp.mkdir()
        meta = dict(schema=1, columns=COLUMNS, blocks=args.blocks, master_seed=args.seed,
                    environment=dict(python=platform.python_version(), numpy=np.__version__,
                                     compiler=compiler, machine=platform.machine()),
                    chains=records)
        (tmp/"manifest.json").write_text(json.dumps(meta, indent=2)+"\n")
        np.savez_compressed(tmp/"blocks.npz", **arrays)
        tmp.rename(args.out)


def selfcheck():
    refs = [(TC, -1.565623788, .843860445), (4.5, -.526165815, .373204553)]
    for t, e, m in refs:
        observed = exact(4, t)
        if observed["states"] != 65536 or max(abs(observed["energy"]-e), abs(observed["abs_m"]-m)) > 1e-8:
            raise ValueError(f"exact reference mismatch: {observed}")
        print(f"L=4 T={t:g} states=65536 E/N={observed['energy']:.9f} |m|={observed['abs_m']:.9f}")
    with tempfile.TemporaryDirectory() as scratch:
        exe, _ = compile_kernel(scratch)
        for L in (2, 3, 4, 11):
            for method in ("metro","wolff"):
                for t in (1.5, TC, 4.5):
                    a, rec = simulate(exe,L,t,method,47,True,8,12,True)
                    b, _ = simulate(exe,L,t,method,47,True,8,12)
                    if not np.array_equal(a,b):
                        raise ValueError("nonrepeatable simulation")
                    expected = a[:,5]*4 if method=="wolff" else 4*rec["stride"]
                    if not np.all(a[:,4]==expected):
                        raise ValueError("neighbor counter mismatch")
    print("24 kernel cases: every transition agrees with full energy and magnetization; replay and counters pass")


def temperature(s):
    return TC if s.lower() == "tc" else float(s)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run", help="simulate new independent chains")
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--sizes", nargs="+", type=int, default=[4,8,16,24])
    r.add_argument("--temperatures", nargs="+", type=temperature, default=[TC,4.5])
    r.add_argument("--seeds", type=int, default=8, help="chains per method and condition")
    r.add_argument("--seed", type=int, default=20261202)
    r.add_argument("--blocks", type=int, default=4096)
    r.add_argument("--warm", type=int, default=1024)
    e = sub.add_parser("exact", help="enumerate periodic square states")
    e.add_argument("--size", type=int, default=4)
    e.add_argument("--temperature", type=temperature, default=TC)
    sub.add_parser("check", help="exact values, kernel audit and replay")
    args = p.parse_args()
    try:
        if args.command == "run":
            run(args)
        elif args.command == "exact":
            if not math.isfinite(args.temperature) or args.temperature <= 0:
                raise ValueError("temperature must be finite and positive")
            print(json.dumps(exact(args.size,args.temperature), indent=2))
        else:
            selfcheck()
    except (OSError, ValueError, subprocess.SubprocessError) as err:
        p.exit(2, f"error: {err}\n")


if __name__ == "__main__":
    main()
