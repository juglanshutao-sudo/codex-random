"""Matched three-source comparison and underflow stress. Reproducible from the seed."""
import json
import random
from math import isfinite

from weigh import run


def samples(n, seed):
    rng = random.Random(seed)
    delay = list("101001")
    for _ in range(n):
        delay.append(str(int(delay[-6]) ^ (rng.randrange(32) == 0)))
    return {"alternating": ("01" * n)[:n], "noisy_lag6": "".join(delay[6:]),
            "segment_change": "0" * (n//2) + ("01" * n)[:n - n//2]}


def main():
    n, seed = 384, 616
    print(f"observations={n} seed={seed}, common prehistory=101001 (take suffix for depth)")
    print("source          depth       loss bits       bits/obs       root split")
    for name, bits in samples(n, seed).items():
        for depth in (0, 2, 6):
            history = "101001"[6-depth:]
            out = run(history, bits, "log", trace=False)
            print(f"{name:<16} {depth:4d} {out['loss_bits']:15.5f} "
                  f"{out['bits_per_observation']:14.5f} {out['root']['split_posterior']:16.9g}")
    rng = random.Random(56819)
    bits = "".join(str(rng.randrange(2)) for _ in range(40_000))
    stress = run("11001100", bits, "log", trace=False)
    print(json.dumps({"stress_observations": len(bits), "depth": stress["depth"],
                      "log2_joint": stress["root"]["weighted"],
                      "finite_loss": isfinite(stress["loss_bits"]),
                      "linear_joint_float": 2 ** stress["root"]["weighted"],
                      "next_p_sum": stress["next_p0"] + stress["next_p1"]}, indent=2))


if __name__ == "__main__":
    main()
