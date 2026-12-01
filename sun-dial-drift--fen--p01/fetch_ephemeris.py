"""Refresh the public JPL input tables into a directory of your choice."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

SAMPLES = {
    "monthly": ("2024-01-01 12:00", "2025-01-01 12:00", "1 month"),
    "daily": ("2023-01-01 12:00", "2023-12-31 12:00", "1 d"),
    "peak": ("2037-01-11 12:00", "2037-01-12 12:00", "1 d"),
}


def source(sample):
    start, end, step = SAMPLES[sample]
    params = dict(COMMAND="10", CENTER="coord@399", COORD_TYPE="GEODETIC",
                  SITE_COORD="0,0,0", MAKE_EPHEM="YES", EPHEM_TYPE="OBSERVER",
                  START_TIME=start, STOP_TIME=end, STEP_SIZE=step, QUANTITIES="42,49",
                  CSV_FORMAT="YES", ANG_FORMAT="DEG", EXTRA_PREC="YES")
    query = urlencode(dict(format="json", **{key: f"'{value}'" for key, value in params.items()}))
    return "https://ssd.jpl.nasa.gov/api/horizons.api?" + query


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("samples", nargs="+", choices=list(SAMPLES))
    args.add_argument("--out", type=Path, required=True)
    opts = args.parse_args()
    opts.out.mkdir(exist_ok=True, parents=True)
    for sample in opts.samples:
        url = source(sample)
        with urlopen(url, timeout=40) as response:
            payload = json.load(response)
        raw = payload.get("result", "")
        if "$$SOE" not in raw or "$$EOE" not in raw:
            raise ValueError(payload.get("error", "missing ephemeris rows"))
        path = opts.out / f"horizons-{sample}.txt"
        path.write_text(raw)
        print(path, url)


if __name__ == "__main__":
    main()
