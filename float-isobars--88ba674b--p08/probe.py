"""V0 probe of mode, source flags and shared-pressure support in real Argo files."""
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.io import netcdf_file


def inspect(path):
    with netcdf_file(path, mmap=False) as ds:
        profiles = []
        for i, mode in enumerate(ds.variables["DATA_MODE"][:]):
            suffix = "" if mode == b"R" else "_ADJUSTED"
            pres = ds.variables["PRES" + suffix]
            temp = ds.variables["TEMP" + suffix]
            mask = ((ds.variables["PRES" + suffix + "_QC"][i] == b"1")
                    & (ds.variables["TEMP" + suffix + "_QC"][i] == b"1")
                    & (pres[i] != pres._FillValue) & (temp[i] != temp._FillValue))
            indices = np.flatnonzero(mask)
            levels = pres[i][indices]
            above = indices[levels >= 100]
            below = indices[levels <= 100]
            bounds = []
            if len(above) and len(below):
                for index in [below[-1], above[0]]:
                    bounds.append([int(index), float(pres[i, index]), float(temp[i, index])])
            profiles.append(dict(index=i, mode=mode.decode(), temperature_column="TEMP" + suffix,
                                 accepted_temp=int(mask.sum()), brackets_at_100_dbar=bounds))
        return dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(), profiles=profiles)


if __name__ == "__main__":
    print(json.dumps([inspect(path) for path in sorted(Path("samples").glob("*.nc"))], indent=2))
