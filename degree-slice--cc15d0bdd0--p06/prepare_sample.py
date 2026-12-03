"""Make the fixed Lincoln sample from NOAA USCRN annual ASCII products."""
import argparse
import csv
import hashlib
import io
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen

FILES = {
    "subhourly": "subhourly01/2024/CRNS0101-05-2024-NE_Lincoln_8_ENE.txt",
    "daily": "daily01/2024/CRND0103-2024-NE_Lincoln_8_ENE.txt",
    "hourly": "hourly02/2024/CRNH0203-2024-NE_Lincoln_8_ENE.txt",
}
BASE = "https://www.ncei.noaa.gov/pub/data/uscrn/products/"


def extract(kind, payload):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["date", "tmin", "tmax"] if kind == "daily" else ["time", "temp"])
    for line in payload.decode("ascii").splitlines():
        fields = line.split()
        if kind == "daily" and "20240501" <= fields[1] <= "20240514":
            date = datetime.strptime(fields[1], "%Y%m%d").date().isoformat()
            writer.writerow([date] + ["" if t == "-9999.0" else t for t in (fields[6], fields[5])])
        elif kind in ("hourly", "subhourly") and "202405010000" <= fields[3]+fields[4] <= "202405150000":
            if kind == "subhourly" and fields[3]+fields[4] == "202405010000":
                continue  # This five-minute bin ends the preceding day.
            stamp = datetime.strptime(fields[3]+fields[4], "%Y%m%d%H%M").isoformat(timespec="minutes")
            writer.writerow([stamp, "" if fields[8] == "-9999.0" else fields[8]])
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="use daily.download and hourly.download in this directory")
    parser.add_argument("--out", type=Path, default=Path("examples"))
    parser.add_argument("--products", nargs="+", choices=list(FILES), default=list(FILES))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for kind in args.products:
        source = FILES[kind]
        if args.local:
            body = (args.local / (kind + ".download")).read_bytes()
        else:
            with urlopen(BASE + source, timeout=60) as response:
                body = response.read()
        data = extract(kind, body).encode()
        path = args.out / (kind + ".csv")
        path.write_bytes(data)
        print(f"{kind}: {BASE+source}\nannual sha256 {hashlib.sha256(body).hexdigest()}"
              f"\nsample sha256 {hashlib.sha256(data).hexdigest()}  {path}  rows={len(data.splitlines())-1}")


if __name__ == "__main__":
    main()
