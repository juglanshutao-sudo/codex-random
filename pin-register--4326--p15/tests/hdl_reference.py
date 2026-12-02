"""Compare freshly simulated CLI output with separate Amaranth circuits (optional)."""
import csv
import io
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

import amaranth
from amaranth import Cat, Module, Signal
from amaranth.sim import Simulator

ROOT = Path(__file__).resolve().parents[1]


def cli(label, stimulus):
    with TemporaryDirectory() as directory:
        source = Path(directory)/"frames.json"
        source.write_text(json.dumps(stimulus))
        output = subprocess.check_output([sys.executable, "-B", ROOT / "beat.py",
                                          ROOT/"examples"/(label + ".net"), source], text=True)
    return list(csv.DictReader(io.StringIO(output)))


def main():
    rng = random.Random(2026)
    resets = [int(i in (0,61,62) or (i >= 95 and rng.randrange(19) == 0)) for i in range(256)]
    decade = cli("decade", [{"reset":r} for r in resets])
    ring = cli("ring", [{} for _ in resets])
    m = Module()
    reset, value = Signal(), Signal(4)
    # Numeric BCD reference, separate from ripple-carry gates in decade.net.
    with m.If(reset | (value == 9)):
        m.d.sync += value.eq(0)
    with m.Else():
        m.d.sync += value.eq(value + 1)
    onehot = Signal(3, init=1)
    m.d.sync += onehot.eq(Cat(onehot[2], onehot[0:2]))
    sim = Simulator(m)
    sim.add_clock(1e-6)

    async def bench(ctx):
        for index, flag in enumerate(resets):
            ctx.set(reset, flag)
            for phase in range(2):
                if phase:
                    await ctx.tick()
                k = 2 * index + phase
                number = sum(int(decade[k][f"q{bit}"]) << bit for bit in range(4))
                rotated = sum(int(ring[k][name]) << bit for bit, name in enumerate("abc"))
                assert number == ctx.get(value), (index+1,phase,number,ctx.get(value))
                assert rotated == ctx.get(onehot), (index+1,phase,rotated,ctx.get(onehot))

    sim.add_testbench(bench)
    sim.run()
    print(f"Amaranth {amaranth.__version__}: {len(resets)} ticks; "
          f"{len(decade)} phases per circuit; 4 counter bits + 3 ring bits matched")


if __name__ == "__main__":
    main()
