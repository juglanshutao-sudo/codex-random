"""Create an original, redistributable fictional weather telemetry fixture."""
import argparse
from pathlib import Path

import numpy as np
from scipy.io import netcdf_file


def make(path, version=2, unlimited=False, writer=netcdf_file):
    with writer(path, "w", version=version) as ds:
        ds.featureType = "timeSeries"
        ds.Conventions = "CF-1.13"
        ds.title = "Harbour and ridge telemetry (synthetic)"
        ds.createDimension("obs", None if unlimited else 6)
        for name, size in [("site", 3), ("width", 5), ("edge", 2)]:
            ds.createDimension(name, size)

        def put(name, kind, dims, values, **attrs):
            v = ds.createVariable(name, kind, dims)
            for key, value in attrs.items():
                setattr(v, key, value)
            v[:] = values

        put("owner", "h", ("obs",), [2, 0, 0, 2, 0, 2],
            instance_dimension="site", long_name="radio station assignment")
        ids = np.array([list(b) for b in [b"CLIFF", b"DEPOT", b"MARSH"]], dtype="u1").view("S1")
        put("callsign", "c", ("site", "width"), ids, cf_role="timeseries_id")
        put("lat", "d", ("site",), [46.0, 46.5, 47.0], standard_name="latitude", units="degrees_north")
        put("lon", "d", ("site",), [-123., -122., -121.], standard_name="longitude", units="degrees_east")
        ticks = np.array([1, 0, 5, 3, 9, 7])
        put("clock", "i", ("obs",), ticks, standard_name="time",
            units="minutes since 2025-01-01", bounds="interval")
        put("interval", "i", ("obs", "edge"), np.column_stack([ticks, ticks + 1]))
        put("drybulb", "h", ("obs",), [220, 143, -32768, 210, 155, 212], standard_name="air_temperature",
            units="K", coordinates="clock lat lon callsign", ancillary_variables="qc",
            scale_factor=np.float32(0.1), add_offset=np.float32(250), _FillValue=np.int16(-32768))
        put("qc", "b", ("obs",), [0, 0, 1, 0, 0, 0], flag_values=np.array([0, 1], dtype="i1"),
            flag_meanings="good missing")
        if not unlimited:
            put("raw_channels", "h", ("edge", "obs"), [range(6), range(100, 106)],
                long_name="dual-channel logger counts")
        zero = ds.createVariable("revision", "i", ())
        zero.data[...] = 4


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists")
    make(args.output)
