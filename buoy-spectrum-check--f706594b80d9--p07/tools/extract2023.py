"""Extract the first 12 spectra and the surrounding 10-minute standard archive rows."""
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path

from scipy.io import netcdf_file

from extract2005 import MET, ROOT, read_source, write_csv


def extract(out, cache):
    out.mkdir(parents=True, exist_ok=True)
    hashes = {}
    window = None
    for kind, suffix in [('swden', 'w'), ('stdmet', 'h')]:
        url = ROOT + f"{kind}/46042/46042{suffix}2023.nc"
        blob = read_source(url, cache)
        hashes[url] = hashlib.sha256(blob).hexdigest()
        with netcdf_file(io.BytesIO(blob), mmap=False) as nc:
            assert nc.station == b'46042'
            variables = nc.variables
            times = variables['time'].data
            if kind == 'swden':
                idx = range(12)
                window = (int(times[0]) - 3600, int(times[11]) + 3600)
                header = [str(round(float(f), 4)) for f in variables['frequency'].data]
                def values(i):
                    return map(str, variables['spectral_wave_density'].data[i, :, 0, 0])
            else:
                idx = [i for i,t in enumerate(times) if window[0] <= t <= window[1]]
                header = list(MET)
                def values(i):
                    return [str(variables[v].data[i, 0, 0]) for v in MET.values()]
            rows = []
            for i in idx:
                stamp = datetime.fromtimestamp(int(times[i]), timezone.utc).isoformat().replace('+00:00', 'Z')
                rows.append(['46042', stamp, *values(i)])
            name = 'spectra' if kind == 'swden' else 'stdmet'
            write_csv(out / f'ndbc_46042_2023_{name}.csv', ['station', 'utc', *header], rows)
    (out / 'extraction2023.json').write_text(json.dumps(hashes, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--cache', type=Path)
    args = parser.parse_args()
    extract(args.out, args.cache)
