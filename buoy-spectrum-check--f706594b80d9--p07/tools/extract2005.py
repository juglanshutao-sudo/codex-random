"""Extract exact-time paired NOAA NDBC observations, using SciPy for classic NetCDF."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

from scipy.io import netcdf_file


ROOT = "https://dods.ndbc.noaa.gov/thredds/fileServer/data/"
SPECTRA = ROOT + "swden/46042/46042w2005.nc"
STANDARD = ROOT + "stdmet/46042/46042h2005.nc"
MET = {"WVHT_m": "wave_height", "DPD_s": "dominant_wpd", "APD_s": "average_wpd",
       "WSPD_m_s": "wind_spd", "WDIR_deg_true": "wind_dir"}


def read_source(url, cache):
    local = cache / url.rsplit("/", 1)[-1] if cache else None
    if local and local.exists():
        return local.read_bytes()
    with urlopen(url, timeout=60) as reply:
        return reply.read()


def write_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("."))
    parser.add_argument("--cache", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    wave, met = read_source(SPECTRA, args.cache), read_source(STANDARD, args.cache)
    spectral_rows, standard_rows = [], []
    height_errors, dominant_period_errors, average_period_errors = [], [], []
    with netcdf_file(io.BytesIO(wave), mmap=False) as waves, netcdf_file(io.BytesIO(met), mmap=False) as weather:
        assert waves.station == weather.station == b"46042"
        stations = waves.comment.decode()
        location = waves.location.decode().strip()
        v, w = waves.variables, weather.variables
        freqs = [float(f"{float(f):.4f}") for f in v["frequency"].data]
        assert len(freqs) == 47 and freqs[0] == .02 and freqs[-1] == .485
        # NDBC's published 47-band table. Band 1 is archived but the NDBC
        # bulk-parameter FAQ gives the typical integration range as bands 2–47.
        widths = [.01] + [.005] * 13 + [.01] * 26 + [.02] * 7
        write_csv(args.out / "ndbc_47_bandwidths.csv", ["frequency_Hz", "bandwidth_Hz"],
                  zip(freqs, widths))
        met_time = {int(t): i for i, t in enumerate(w["time"].data)}
        selected_before_qc = 0
        for i, t in enumerate(v["time"].data):
            dt = datetime.fromtimestamp(int(t), timezone.utc)
            if dt.day not in (1, 15) or dt.hour not in (0, 12) or dt.minute != 0:
                continue
            if int(t) not in met_time:
                continue
            selected_before_qc += 1
            j = met_time[int(t)]
            observed = {}
            for key, var in MET.items():
                x = float(w[var].data[j, 0, 0])
                observed[key] = None if x == float(w[var]._FillValue) else round(x, 3)
            density = v["spectral_wave_density"].data[i, :, 0, 0]
            if ((density == v["spectral_wave_density"]._FillValue).any()
                    or (density < 0).any() or any(observed[k] is None for k in ("WVHT_m", "DPD_s", "APD_s"))):
                continue
            density = [float(str(x)) for x in density]
            stamp = dt.isoformat(timespec="seconds").replace("+00:00", "Z")
            spectral_rows.append(["46042", stamp, *density])
            standard_rows.append(["46042", stamp, *observed.values()])
            m0 = sum(s*b for s, b in zip(density[1:], widths[1:]))
            hm0 = 4*m0**.5
            height_errors.append(abs(hm0-observed["WVHT_m"]))
            m2 = sum(s*b*f*f for s, b, f in zip(density[1:], widths[1:], freqs[1:]))
            average_period_errors.append(abs((m0/m2)**.5 - observed["APD_s"]))
            peak = max(density[1:])
            candidate_periods = [1/f for s, f in zip(density[1:], freqs[1:]) if s == peak]
            dominant_period_errors.append(min(abs(p - observed["DPD_s"]) for p in candidate_periods))
    write_csv(args.out / "ndbc_46042_2005_spectra.csv", ["station", "utc", *freqs], spectral_rows)
    write_csv(args.out / "ndbc_46042_2005_stdmet.csv", ["station", "utc", *MET], standard_rows)
    summary = {
        "station": "46042", "name": stations, "location_as_archived": location,
        "raw_files_sha256": {SPECTRA: hashlib.sha256(wave).hexdigest(),
                             STANDARD: hashlib.sha256(met).hexdigest()},
        "rule": "All exact UTC matches on days 1 and 15, 00:00 and 12:00 in 2005. Exclude flagged/negative spectra or missing WVHT/DPD/APD.",
        "potential_grid_stamps": 48, "exact_matches_at_grid_times": selected_before_qc,
        "retained_observations": len(spectral_rows),
        "first_utc": spectral_rows[0][1], "last_utc": spectral_rows[-1][1],
        "Hm0_excluding_0.02_vs_WVHT_mae_m": sum(height_errors)/len(height_errors),
        "Hm0_excluding_0.02_vs_WVHT_max_abs_diff_m": max(height_errors),
        "peak_bin_period_vs_DPD_max_abs_diff_s": max(dominant_period_errors),
        "sqrt_m0_over_m2_vs_APD_max_abs_diff_s": max(average_period_errors),
        "spectrum_units": "m^2/Hz", "frequency_units": "Hz",
        "standard_product": "published separately, derives from buoy wave processing and is not independent instrumentation",
    }
    (args.out / "extraction2005.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
