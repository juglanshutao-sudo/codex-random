"""Re-create both compact person extracts and the published comparison rows."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

BASE = "https://www2.census.gov/programs-surveys/acs"
SOURCES = {
    "csv_pdc.zip": (BASE + "/data/pums/2023/1-Year/csv_pdc.zip", "5f52789ae639383853384bce41d118050d15dd98bf59ff7040f105732ab77f5c"),
    "csv_pwy.zip": (BASE + "/data/pums/2023/1-Year/csv_pwy.zip", "5d050cce339aa48550cae6474b89171c4a0452f7c99252786340c9d189d29857"),
    "pums_estimates_23.csv": (BASE + "/tech_docs/pums/estimates/pums_estimates_23.csv", "b57db8faaa85887695bc07c437337e3827f83c54515014c7264c22e4af7cae88"),
}
COLUMNS = ["AGEP", "SEX", "PWGTP", *[f"PWGTP{i}" for i in range(1, 81)]]


def fetch(name, cache):
    url, digest = SOURCES[name]
    if cache and (cache / name).is_file():
        data = (cache / name).read_bytes()
    else:
        with urlopen(url, timeout=60) as stream:
            data = stream.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Upstream bytes changed for {name}. Review the release before rebuilding.")
    return data


def project(archive, member, select):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, COLUMNS, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    with ZipFile(io.BytesIO(archive)) as z, z.open(member) as raw:
        for row in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")):
            if select(row):
                writer.writerow(row)
    return out.getvalue().encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--cache", type=Path, help="Directory containing upstream downloads by filename")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    dc = project(fetch("csv_pdc.zip", args.cache), "psam_p11.csv", lambda row: True)
    with (args.out / "dc_person.csv.gz").open("wb") as file:
        with gzip.GzipFile(fileobj=file, mode="wb", filename="", mtime=0) as zipped:
            zipped.write(dc)
    wy = project(fetch("csv_pwy.zip", args.cache), "psam_p56.csv", lambda row: int(row["AGEP"]) >= 85)
    (args.out / "wy_age85plus_public_person.csv").write_bytes(wy)
    published = fetch("pums_estimates_23.csv", args.cache).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(published))
    with (args.out / "official.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, reader.fieldnames, lineterminator="\n")
        writer.writeheader()
        for row in reader:
            if row["STATE"] in {"11","56"} and (row["CHARACTERISTIC"].startswith("Age ") or
                    row["CHARACTERISTIC"] in {"Total population","Total males (SEX=1)","Total females (SEX=2)"}):
                writer.writerow(row)
    print(json.dumps({"DC_people": dc.count(b"\n")-1, "WY_people_85plus": wy.count(b"\n")-1,
                      "DC_uncompressed_sha256": hashlib.sha256(dc).hexdigest(),
                      "WY_sha256": hashlib.sha256(wy).hexdigest()}, indent=2))


if __name__ == "__main__":
    main()
