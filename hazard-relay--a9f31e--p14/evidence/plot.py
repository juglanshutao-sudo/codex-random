"""Render observed VCD wires; optionally shade when two wires disagree."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from waveform import differences, read_vcd, select


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, default=HERE / "reconvergent.vcd")
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--signals", nargs="+", metavar="WIRE", help="choose display order; default: all")
    parser.add_argument("--compare", nargs=2, metavar=("A", "B"),
                        help="shade intervals where A differs from B")
    args = parser.parse_args()
    output = args.output or args.input.with_suffix(".png")
    try:
        wave = read_vcd(args.input)
        names = select(wave, args.signals)
        spans = differences(wave, *args.compare) if args.compare else []
        if output.exists() and output.samefile(args.input):
            raise ValueError("plot would overwrite the input VCD")
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(len(names), 1, sharex=True, squeeze=False,
                                 figsize=(8, 1.3 + .59*len(names)))
        colors = dict(zip(args.compare or [], ["#a24322", "#15745a"]))
        for ax, name in zip(axes[:, 0], names):
            points = wave.signals[name] + [(wave.end, wave.signals[name][-1][1])]
            ts, vs = zip(*points)
            for start, end in spans:
                ax.axvspan(start, end, color="#edb95a", alpha=.25)
            ax.step(ts, vs, where="post", color=colors.get(name, "#25496a"), linewidth=2)
            ax.set(ylim=(-.3, 1.3), yticks=[0, 1], xlim=(0, max(1, wave.end)))
            ax.set_ylabel(name, rotation=0, ha="right", va="center")
            ax.spines[["top", "right", "bottom"]].set_visible(False)
            ax.tick_params(labelsize=8, length=2)
        title = f"{args.input.stem}  /  gate timing"
        if args.compare:
            title += f"  /  {'shaded = disagreement' if spans else 'signals agree throughout'}"
        axes[0, 0].set_title(title, loc="left", fontsize=12)
        axes[-1, 0].set_xlabel("Time (ns)")
        fig.tight_layout(h_pad=.2)
        fig.savefig(output, dpi=140)
        plt.close(fig)
        print(f"wires={','.join(names)} end_ns={wave.end} disagreement_ns={spans} output={output.name}")
    except (ValueError, OSError, ImportError) as exc:
        parser.exit(2, f"plot: {exc}\n")


if __name__ == "__main__":
    main()
