"""V0: calculate the two preregistered quantities directly from the printed table."""
import csv
from pathlib import Path
from statistics import median

data = Path(__file__).parent / "data/phetmatsri_2013.csv"
low_stokes, low_faxen, high_faxen = [], [], []
with data.open() as stream:
    print("lambda,k,Stokes_signed_pct,Faxen5_signed_pct")
    for row in csv.DictReader(stream):
        r, k = float(row["lambda"]), float(row["k"])
        f = 1 - 2.10444*r + 2.08877*r**3 - 0.94813*r**5
        e0, e5 = 100*(k-1), 100*(k*f-1)
        print(f"{r:.2f},{k},{e0:.6f},{e5:.6f}")
        if r <= .31:
            low_stokes.append(abs(e0))
            low_faxen.append(abs(e5))
        if r >= .80:
            high_faxen.append(abs(e5))
print(f"small median absolute errors (%): {median(low_stokes):.6f}, {median(low_faxen):.6f}")
print(f"strong confinement >100%: {sum(e > 100 for e in high_faxen)}/{len(high_faxen)}")
