"""Independent pairwise CF date oracle on the three serialized fixture files."""
from itertools import combinations
from pathlib import Path
import cftime
from netCDF4 import Dataset
from specimens import examples

def main():
    folder = Path("examples")
    examples(folder)
    rows = []
    for name in ["blue", "inset", "red"]:
        path = folder / (name + ".nc")
        with Dataset(path) as ds:
            t = ds["time"]
            dates = cftime.num2date(ds[t.bounds][:], t.units, t.calendar)
            for i, (left, right) in enumerate(dates):
                rows.append((f"{path.name}#{i}", left, right))
    observed = []
    for (a, a0, a1), (b, b0, b1) in combinations(rows, 2):
        left, right = max(a0, b0), min(a1, b1)
        if left <= right:
            kind = "touch" if left == right else "overlap"
            observed.append((a,b,kind))
            print(a, b, kind, left.isoformat(), right.isoformat())
    assert observed == [('blue.nc#0','red.nc#1','touch'), ('inset.nc#0','red.nc#1','overlap'),
                        ('red.nc#0','red.nc#1','touch')]
    print("Verified 3 contacts, of which 1 has positive duration.")
if __name__ == "__main__":
    main()
