"""Actual-data reduction comparison PNG; no generated or browser imagery."""
import argparse
from collections import Counter
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reduction", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("choose a fresh output PNG")
    cert = json.loads((args.reduction / "certificate.json").read_text())
    spec = json.loads((args.reduction / "witness.json").read_text())
    if cert["best_selected"] is None:
        parser.error("there is no verified best failure to render")
    source = (args.reduction / "best/input.bin").read_bytes()
    original = (args.reduction / "original/recovered.bin").read_bytes()
    reduced = (args.reduction / "best/recovered.bin").read_bytes()
    colors = {"paper": "#f7f5ee", "ink": "#253a39", "teal": "#237d78", "amber": "#b67c2c", "red": "#b54536", "muted": "#667673"}
    fig = plt.figure(figsize=(14, 8.8), dpi=150, facecolor=colors["paper"])
    grid = fig.add_gridspec(2, 2, height_ratios=[1, 1.65], width_ratios=[.8, 1.7], left=.05, right=.96,
                          bottom=.1, top=.80, hspace=.46, wspace=.28)
    fig.text(.05, .94, "WINDOW COURIER / FAULT WITNESS", fontsize=22, weight="bold", color=colors["ink"])
    fig.text(.05, .895, f"{cert['status']}  |  {cert['target']['failure_class']}  |  {cert['runs_used']} actual simulations",
             fontsize=12, color=colors["muted"])
    fig.text(.05, .858, "Fixed source + configuration + exact erroneous bytes. Whole-intervention deletion only.",
             fontsize=10, color=colors["muted"])
    counts = fig.add_subplot(grid[0, 0], facecolor=colors["paper"])
    values = [len(cert["initial_selected"]), len(cert["best_selected"])]
    counts.barh([1, 0], values, height=.44, color=[colors["amber"], colors["teal"]])
    counts.set_yticks([])
    counts.set_xlim(0, max(values + [1]) + 1)
    counts.set_ylim(-.65, 1.85)
    counts.set_xticks([])
    counts.set_title("NETWORK INTERVENTIONS", loc="left", fontsize=11, weight="bold", color=colors["ink"], pad=15)
    for y, value in zip([1, 0], values):
        counts.text(value + .1, y, str(value), va="center", fontsize=15, weight="bold", color=colors["ink"])
    for y, label in ((1, "Initial selection"), (0, "Retained")):
        counts.text(0, y + .34, label, fontsize=11, color=colors["ink"])
    for spine in counts.spines.values():
        spine.set_visible(False)
    counts.tick_params(axis="y", length=0, labelsize=11)
    matrix = fig.add_subplot(grid[0, 1], facecolor=colors["paper"])
    matrix.axis("off")
    matrix.set_title("ACTUAL BYTE OUTPUT / FIRST 16 POSITIONS", loc="left", fontsize=11, weight="bold", color=colors["ink"], pad=15)
    shown = min(16, max(len(source), len(original), len(reduced)))
    matrix.set_xlim(-2.6, max(shown, 1))
    matrix.set_ylim(3.35, -.55)
    for i in range(shown):
        matrix.text(i + .42, -.28, str(i), ha="center", fontsize=8, color=colors["muted"])
    for row, (label, data) in enumerate((("Source", source), ("Original", original), ("Reduced", reduced))):
        matrix.text(-.2, row + .45, label, ha="right", va="center", fontsize=10, color=colors["ink"])
        for column in range(shown):
            differs = column >= len(data) or column >= len(source) or data[column] != source[column]
            color = colors["red"] if differs else colors["teal"]
            matrix.add_patch(Rectangle((column, row + .1), .86, .72, facecolor=color, alpha=.13, edgecolor="none"))
            value = f"{data[column]:02x}" if column < len(data) else "--"
            matrix.text(column + .43, row + .46, value, ha="center", va="center", family="monospace", fontsize=11, color=color)
    ledger = fig.add_subplot(grid[1, :], facecolor=colors["paper"])
    ledger.axis("off")
    clean = spec["clean_copies"]
    rows, occurrences = [], Counter()
    for decision in spec["baseline"]["decisions"]:
        wire = decision["wire_hex"]
        occurrences[wire] += 1
        item = f"d{decision['tx']:06d}"
        if decision["copies"] != clean and item in cert["initial_selected"]:
            state = "RETAINED" if item in cert["best_selected"] else "removed"
            copies = ", ".join(str(copy["delay"]) + (" + bit flip" if "flip_byte" in copy else "") for copy in decision["copies"]) or "loss"
            payload_label = " / " + bytes.fromhex(wire)[12:-4].hex()[:8] if decision["kind"] == "DATA" else ""
            rows.append((item, f"{decision['kind']} e{decision['epoch']}:s{decision['seq']}" + payload_label,
                         str(occurrences[wire]), copies, state))
    shown_rows = rows[:16]
    table = ledger.table(cellText=shown_rows, colLabels=["Origin ID", "Wire address / DATA hex", "Wire occurrence", "Copy delays (ticks)", "Decision"],
                         colWidths=[.15, .24, .17, .26, .18], cellLoc="left", colLoc="left", bbox=[0, .08, 1, .84])
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    for (row, col), cell in table.get_celld().items():
        cell.set_edgecolor(colors["paper"])
        cell.set_linewidth(2)
        cell.set_facecolor("#e4eae4" if row == 0 else "#edf0ea" if row % 2 else colors["paper"])
        cell.get_text().set_color(colors["ink"])
        if row == 0:
            cell.get_text().set_weight("bold")
        elif col == 4:
            retained = shown_rows[row - 1][-1] == "RETAINED"
            cell.get_text().set_color(colors["teal"] if retained else colors["muted"])
            cell.get_text().set_weight("bold" if retained else "normal")
    ledger.set_title(f"GUARDED CHOICES / {len(shown_rows)} OF {len(rows)} SHOWN", loc="left", fontsize=11, weight="bold", color=colors["ink"], pad=8)
    outcomes = ", ".join(f"remove {row['removed']}: {row['outcome']}" for row in cert["neighbors"][:5])
    fig.text(.05, .065, "Final neighbors — " + (outcomes or "empty retained set"), fontsize=9, color=colors["ink"])
    fig.text(.05, .033, "Actual saved artifacts. 1-minimal is scoped to one whole deletion; global minimum is not claimed. Render, not screenshot.",
             fontsize=9, color=colors["muted"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(args.output)


if __name__ == "__main__":
    main()
