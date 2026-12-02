"""Author-generated seam fixtures and a reproducible extraction from NOAA reanalysis."""
from pathlib import Path
import argparse
import hashlib
from netCDF4 import Dataset

DEFAULT = "hours since 2001-01-01"
UPSTREAM_SHA = "c606b89c35970a2983b914b76df4adbb409003ef34aa7cfd7f582e41f307482b"


def write_slice(path, values, bounds=None, *, units=DEFAULT, calendar="proleptic_gregorian",
                fmt="NETCDF3_CLASSIC", variable="time"):
    with Dataset(path, "w", format=fmt) as ds:
        ds.createDimension(variable, len(values))
        ds.Conventions = "CF-1.12"
        coord = ds.createVariable(variable, "f8", (variable,))
        coord.standard_name = "time"
        coord.calendar = calendar
        coord.units = units
        coord[:] = values
        if bounds is not None:
            ds.createDimension("nv", 2)
            coord.bounds = "edges"
            ds.createVariable("edges", "f8", (variable, "nv"))[:] = bounds
        ds.createVariable("signal", "f4", (variable,))[:] = list(range(len(values)))


def examples(dest):
    dest.mkdir(parents=True, exist_ok=True)
    write_slice(dest / "red.nc", [12, 36], [[0, 24], [24, 48]])
    write_slice(dest / "blue.nc", [1.5], [[1, 2]], units="days since 2001-01-02", fmt="NETCDF4")
    write_slice(dest / "inset.nc", [4], [[3, 5]], units="hours since 2001-01-02")


def extract_air(src, dest):
    if hashlib.sha256(src.read_bytes()).hexdigest() != UPSTREAM_SHA:
        raise ValueError("NOAA example sha256 mismatch; check upstream revision")
    with Dataset(src) as source:
        for name, start, stop in [("north", 0, 4), ("south", 4, 8)]:
            output = dest / f"air-{name}.nc"
            with Dataset(output, "w", format="NETCDF3_CLASSIC") as ds:
                ds.source = "NOAA PSL NCEP/NCAR Reanalysis 1, xarray-data air_temperature.nc"
                ds.history = f"Source rows [{start},{stop}), lat=75N, lon=200E. Names label shards."
                ds.createDimension("time", stop-start)
                for name in ("time", "air"):
                    v = source.variables[name]
                    v.set_auto_maskandscale(False)
                    target = ds.createVariable(name, v.dtype, ("time",))
                    target.setncatts({k: v.getncattr(k) for k in v.ncattrs() if k != "_FillValue"})
                    target.set_auto_maskandscale(False)
                    target[:] = v[start:stop] if name == "time" else v[start:stop, 0, 0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--air-source", type=Path)
    args = parser.parse_args()
    destination = Path("examples")
    examples(destination)
    if args.air_source:
        extract_air(args.air_source, destination)
