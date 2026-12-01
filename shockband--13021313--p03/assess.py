"""Read saved results, test prespecified conditions and report contrasts."""
import argparse
import csv
from pathlib import Path
import numpy as np
from shockband import design, SCENARIOS, radius

def assess(folder):
    with (folder / "contrasts.csv").open() as f:
        rows = {tuple(row[k] for k in ("scenario","phase","method","baseline","metric")):
                tuple(float(row[k]) for k in ("mean","lo95","hi95")) for row in csv.DictReader(f)}
    settings = [
        ("Persistent rise","rise","settled","rolling49","fixed49"),
        ("Stable process","stable","all","rolling19","fixed199"),
        ("Return after pulse","pulse","early","rolling49","fixed49"),
        ("High-scale weekends","weekly","weekends","calendar49","rolling49"),
        ("Stable, same update","stable","all","rolling19","rolling199")
    ]
    table = ["| Setting | Candidate minus baseline | Coverage difference (pp) | Width difference | Interval score difference |",
             "|---|---|---:|---:|---:|"]
    for label,scenario,phase,name,base in settings:
        cells=[]
        for metric in ["coverage","width","score"]:
            scale = 100 if metric == "coverage" else 1
            m,l,h = [v*scale for v in rows[scenario,phase,name,base,metric]]
            cells.append(f"{m:+.2f} [{l:+.2f}, {h:+.2f}]")
        table.append(f"| {label} ({phase}) | {name} − {base} | " + " | ".join(cells) + " |")
    def val(i,metric):
        return rows[(*settings[i][1:],metric)]
    tape=np.load(folder / "innovations.npy",allow_pickle=False)
    exact = True
    for s in SCENARIOS:
        errors=np.abs(tape*design(s)[2])
        # One forecast suffices here; check every independent path and both equal-size pairs.
        for w in [49,199]:
            fixed=radius(errors[:,:200],w,False)
            rolling=radius(errors[:,:200],w,True)
            exact &= np.array_equal(fixed,rolling)
    checks = [
        val(0,"coverage")[1] > .2 and val(0,"score")[2] < 0,
        exact, val(1,"score")[1] > 0,
        val(3,"coverage")[1] > .1 and val(3,"score")[2] < 0]
    print("# Shockband experiment results\n")
    print("One nominal 90% interval is issued per synthetic day. Lower interval score is better. "
          "Brackets give 95% Monte Carlo intervals from paired path means.\n")
    print("\n".join(table))
    print("\nThe last row holds the rolling update policy fixed while changing only "
          "the amount of history. It is a secondary mechanism check for H3, "
          "whose preregistered comparison also changes the update policy. "
          "The weekend method is supplied with the true recurring scale multiplier.")
    print("\nProtocol check outcomes (see protocol.md for the exact criteria):\n")
    for index,ok in enumerate(checks,1):
        print(f"- H{index} — {'supported within the simulation' if ok else 'criterion unmet'}")
    print("\nThe stable, weekly and pulse scenarios use matched Gaussian innovations. "
          "These simulation error bars describe repeated paths under this design. "
          "They do not quantify uncertainty about a real demand system.")

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    assess(p.parse_args().folder)
