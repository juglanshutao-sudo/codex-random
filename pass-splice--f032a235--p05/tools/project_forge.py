"""Reproduce the two LAS 2.0 excerpts from the pinned GDR ZIP. No downloads."""
import argparse
import csv
import hashlib
import io
import zipfile
from decimal import Decimal
from pathlib import Path

ZIP_SHA = "f691f38279c40193c89a82183570262211ab38b150cddeee792c7cf48d0261d9"
CURVES = ["DEPT", "GR_STGC", "CALI", "PHIX"]


def project(archive, output, full=False):
    blob = archive.read_bytes()
    if hashlib.sha256(blob).hexdigest() != ZIP_SHA:
        raise ValueError("archive checksum mismatch")
    output.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(blob)) as zipped, (output / "origin.csv").open("w", newline="") as f:
        trace = csv.writer(f, lineterminator="\n")
        trace.writerow(["excerpt", "depth_ft", "data_line", "zip_member", "original_line", "member_sha256"])
        for label in ["Main", "Repeat"]:
            member = next(n for n in zipped.namelist() if label + " Pass" in n)
            raw = zipped.read(member)
            checksum = hashlib.sha256(raw).hexdigest()
            lines = raw.decode("latin-1").splitlines()
            start = next(i for i, line in enumerate(lines) if line.startswith("~C"))
            data = next(i for i, line in enumerate(lines) if line.startswith("~A"))
            definitions = [l for l in lines[start+1:data] if l.strip() and not l.startswith("#")]
            names = [l.split(".")[0].strip() for l in definitions]
            columns = [names.index(c) for c in CURVES]
            records = []
            for number, line in enumerate(lines[data+1:], data+2):
                values = line.split()
                if full or Decimal("3199.5") <= Decimal(values[0]) <= Decimal("3205"):
                    records.append((number, [values[i] for i in columns]))
            filename = label.lower() + ".las"
            header = ["~Version", "VERS. 2.0 : version", "WRAP. NO : one record per line",
                      "~Well", f"STRT.F {records[0][1][0]} : first depth",
                      f"STOP.F {records[-1][1][0]} : last depth", "STEP.F 0.5 : increment",
                      "NULL. -999.25 : missing", "WELL. FORGE 78B-32 : well",
                      "API. NRC 42-00090-03 : operator identifier", "~Parameter",
                      "LMF. KB : logging measured from", "~Curve"]
            header.extend(definitions[i].strip() for i in columns)
            header += ["~ASCII"]
            body = []
            for line, values in records:
                body.append(" ".join(values))
                trace.writerow([filename, values[0], len(header)+len(body), member, line, checksum])
            (output / filename).write_text("\n".join(header+body)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--full",action="store_true",help="retain every measured depth in the two original runs")
    args = parser.parse_args()
    project(args.archive, args.output, args.full)
