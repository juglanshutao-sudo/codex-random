"""Convert the five bundled IODP tables into the portable, one-site CSV format."""
import argparse
import csv
import hashlib
import json
import re
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

BASE = Path(__file__).resolve().parent
HASHES = {
    "363_109_T21": "da59d9fb68570c803dd7e8f140eeb8f7076d063dbc45ee4eb8762d7289f2bf4b",
    "363_109_T22": "d2706439d2dc41b89874e02a2997e6547b1c530edbd6f56690f822bbc95004ee",
    "363_109_T24": "fd6a82dac443e6513b4f465f7f2654307c4e4c0e0a1ce77bb62046beb0ab66bc",
    "363_205_T01": "f0ebb6a10c9c27c0c7e8ffa8649185b19f11a847f8c1731498dafbd1cc9d7f70",
    "363_205_T02": "d9c662a171226fa14d4eca1bdfaa56ceb1836a7b03dd997954a9560c46f55b3c",
}


def rows(key):
    path = BASE / "source" / (key+".csv")
    if hashlib.sha256(path.read_bytes()).hexdigest() != HASHES[key]:
        raise ValueError(f"checksum differs from the cited publication: {path}")
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def write(path, header, values):
    with path.open("x", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header.split())
        w.writerows(values)


def build(out):
    out.mkdir()
    for edition in ("old", "new"):
        (out/edition).mkdir()
    m = dict(expedition="363",site="U1488", model="core_translation",
             old="Rosenthal et al. 2018 • shipboard", new="Drury et al. 2021 • revised")
    (out/"case.json").write_text(json.dumps(m, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    offsets = []
    for n, r in enumerate(rows("363_109_T21")[6:], 7):
        if r[0].startswith("363-"):
            hole = re.fullmatch("363-U1488([ABC])-", r[0])[1]
        elif r[0]:
            offsets.append([hole,r[0],r[3],f"T21:{n}"])
    write(out/"old"/"offsets.csv", "hole core offset_m source_row", offsets)
    revised = rows("363_205_T01")[6:]
    write(out/"new"/"offsets.csv", "hole core offset_m source_row",
          [(r[1],r[2]+r[3],r[6],f"T1:{n}") for n,r in enumerate(revised,7)])
    old_segments = []
    for n, r in enumerate(rows("363_109_T22")[7:], 8):
        match = re.fullmatch(r"U1488([ABC])-(\w+)-.+",r[0])
        assert match and r[3].startswith(f"U1488{match[1]}-{match[2]}-")
        old_segments.append([f"T22:{n}",*match.groups(),r[1],r[4]])
    write(out/"old"/"splice.csv", "segment_id hole core from_csf_m to_csf_m", old_segments)
    write(out/"new"/"splice.csv", "segment_id hole core from_csf_m to_csf_m",
          [(f"T2:{n}",r[1],r[2]+r[3],r[6],r[10]) for n,r in enumerate(rows("363_205_T02")[7:],8)])
    sections = {}
    analyses = defaultdict(dict)
    raw = rows("363_109_T24")
    for n, r in enumerate(raw[6:],7):
        addr = (r[2], r[3]+r[4], r[5])
        top = Decimal(r[8]) - Decimal(r[6])/100
        assert sections.setdefault(addr,top) == top
        analyses[(*addr,r[6],r[7])][f"T24:{n}"] = dict(zip(raw[5][9:],r[9:]))
    sections["B","2H","2"] = Decimal("2.40")  # T22:9 and T2:9
    samples = []
    for k, records in analyses.items():
        label = "U1488" + "-".join(k)
        samples.append([label,*k,"published_interval",json.dumps(records,ensure_ascii=False)])
    for label, lo, hi in [("tie-band","100","110"),("tie-point","105","105")]:
        samples.append([f"demo-{label}", "B", "2H", "2", lo, hi, "constructed", "{}"])
    write(out/"sections.csv", "hole core section top_csf_m length_cm",
          [(*k, format(v,"f"),"") for k,v in sections.items()])
    write(out/"samples.csv", "sample_id hole core section top_cm bottom_cm origin measurements", samples)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output",type=Path,help="new folder, parent must exist")
    build(cli.parse_args().output)
