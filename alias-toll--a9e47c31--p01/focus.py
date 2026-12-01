"""Post-primary sensitivity experiment: direct and component crossover measurements."""
import argparse
import csv
import random
from pathlib import Path
from statistics import median

from experiment import Alias, Cumulative, SNAPSHOTS, bank, elapsed, save_csv, summarize
from sampling import audit
from time import process_time_ns

SIZES = (4096, 4093)
GRID = (8192, 10240, 12288, 14336, 16384, 20480, 24576, 32768)
FIRST_SEED = 944773


def draw_only(tables, draws, seed):
    randrange = random.Random(seed).randrange
    checksum = 0
    start = process_time_ns()
    for table in tables:
        decode, bound = table.decode, table.tickets
        for _ in range(draws):
            checksum += decode(randrange(bound))
    return process_time_ns() - start, checksum


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    mixed, components = [], []
    for n in SIZES:
        for rep in range(7):
            seed = FIRST_SEED + rep
            versions = bank(n, "dense", seed)
            tables = {cls: [cls(w) for w in versions] for cls in (Alias, Cumulative)}
            for w, cdf, alias in zip(versions, tables[Cumulative], tables[Alias]):
                audit(w, cdf, alias)
            for cls in tables:
                elapsed(cls, versions, 32, 1, seed)
            order = list(GRID)
            random.Random(seed).shuffle(order)
            for draws in order:
                methods = (Alias, Cumulative) if (rep + GRID.index(draws)) % 2 else (Cumulative, Alias)
                draw_seed = seed * 65537 + draws
                obs = {cls: elapsed(cls, versions, draws, 1, draw_seed) for cls in methods}
                mixed.append(dict(n=n, shape="dense", rep=rep, draws=draws, epochs=SNAPSHOTS,
                                  weight_seed=seed, draw_seed=draw_seed, first=methods[0].__name__,
                                  alias_ns=obs[Alias][0], cdf_ns=obs[Cumulative][0],
                                  alias_checksum=obs[Alias][1], cdf_checksum=obs[Cumulative][1]))
            draw_seed = seed * 65537
            methods = (Alias, Cumulative) if rep % 2 else (Cumulative, Alias)
            build = {cls: elapsed(cls, versions, 0, 4, draw_seed)[0] for cls in methods}
            hot = {cls: draw_only(tables[cls], GRID[-1], draw_seed) for cls in reversed(methods)}
            builds, samples = 4 * SNAPSHOTS, SNAPSHOTS * GRID[-1]
            extra_build = (build[Alias] - build[Cumulative]) / builds
            saved_draw = (hot[Cumulative][0] - hot[Alias][0]) / samples
            prediction = extra_build / saved_draw if min(extra_build, saved_draw) > 0 else ""
            components.append(dict(n=n, rep=rep, seed=seed, build_epochs=builds, hot_draws=samples,
                                   build_first=methods[0].__name__, hot_first=methods[-1].__name__,
                                   alias_build_ns=build[Alias], cdf_build_ns=build[Cumulative],
                                   alias_hot_ns=hot[Alias][0], cdf_hot_ns=hot[Cumulative][0],
                                   alias_hot_checksum=hot[Alias][1], cdf_hot_checksum=hot[Cumulative][1],
                                   predicted_draws=round(prediction) if prediction != "" else ""))
    stats = summarize(mixed)
    save_csv(out / "pairs.csv", mixed)
    save_csv(out / "components.csv", components)
    save_csv(out / "grid.csv", stats)
    for n in SIZES:
        slice_ = [r for r in stats if r["n"] == n]
        predictions = [r["predicted_draws"] for r in components
                       if r["n"] == n and r["predicted_draws"] != ""]
        print(n, [(r["draws"], r["verdict"], r["alias_wins"]) for r in slice_])
        print("component prediction (median, usable replicates):",
              median(predictions) if predictions else "unavailable", len(predictions))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("focus-data"))
    run(parser.parse_args().out)
