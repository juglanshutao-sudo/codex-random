"""Audit two pinned OME series, re-open each physical page and compare its logical address."""
import argparse
from collections import Counter
import csv
import hashlib
import io
from itertools import product
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from PIL import Image

BASE = Path(__file__).resolve().parents[1]
SERIES = {
    "3D": (1, 20, 2, "fb29e6606b0881d8ca8f55866cd25338f9f4969ff63189e4dc0ffd4db38beb24"),
    "4D": (10, 43, 2, "5302ba69f9ab99743b92b2338f9e46743b71ba3c33a65efc55efc25e1414073c"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def physical(dataset, z, t, c):
    if dataset == "3D":
        return f"tubhiswt_C{c}.ome.tif", t
    return f"tubhiswt_C{c}_TP{t}.ome.tif", z


def cli(entry, *flags, expected_status=0):
    result = subprocess.run([sys.executable, "-B", BASE/"plane_docket.py", entry, *map(str, flags)],
                            text=True, capture_output=True)
    require(result.returncode == expected_status, f"unexpected CLI exit {result.returncode}: {result.stderr}")
    return result.stdout


def verify(dataset, archive, export):
    nz, nt, nc, expected_sha = SERIES[dataset]
    digest = hashlib.sha256()
    with archive.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    require(digest.hexdigest() == expected_sha, "archive SHA-256 mismatch")
    print(f"{archive.name} bytes={archive.stat().st_size} sha256={expected_sha}")
    expected = {coord: physical(dataset, *coord) for coord in product(range(nz),range(nt),range(nc))}
    members = sorted({file for file, ifd in expected.values()})
    frames = Counter(file for file, ifd in expected.values())
    with TemporaryDirectory(prefix="plane-docket-") as tmp, ZipFile(archive) as pack:
        directory = Path(tmp)
        for member in members:
            with pack.open(f"tubhiswt-{dataset}/{member}") as src, (directory/member).open("wb") as dest:
                shutil.copyfileobj(src, dest)
        first = directory / physical(dataset, 0, 0, 0)[0]
        last_name, last_ifd = physical(dataset, nz-1, nt-1, nc-1)
        last = directory / last_name
        table = cli(first)
        require(cli(last) == table, "changing the entry file changed the mapping")
        records = list(csv.DictReader(io.StringIO(table)))
        require(len(records) == len(expected), "unexpected inventory row count")
        by_file = {name: [] for name in members}
        visited = set()
        for row in records:
            coord = tuple(int(row[a]) for a in ("z", "t", "c"))
            actual = (row["file"], int(row["ifd"]))
            require(coord not in visited and expected.get(coord) == actual, f"address mismatch: {row}")
            require(row["status"] == "mapped", f"uncertain mapping: {row}")
            visited.add(coord)
            by_file[row["file"]].append(row)
        identities = set()
        # Independently traverse physical IFDs with Pillow, without using tiff_index or pixels.
        for name in members:
            with Image.open(directory / name) as image:
                require(image.n_frames == frames[name], f"frame count mismatch: {name}")
                uid = ET.fromstring(image.tag_v2[270]).attrib["UUID"]
                require(uid not in identities, f"duplicate root UUID: {name}")
                identities.add(uid)
                for row in by_file[name]:
                    image.seek(int(row["ifd"]))
                    require(image.size == (512,512) and image.tag_v2.get(277,1) == 1, f"page metadata: {row}")
                    require(row["uuid"] == uid, f"file identity: {row}")
        fwd = cli(first, "--plane", nz-1, nt-1, nc-1)
        rev = cli(first, "--page", last.name, last_ifd)
        require(fwd == rev and len(list(csv.DictReader(io.StringIO(fwd)))) == 1, "final address round trip")
        print(f"Z={nz} T={nt} C={nc} files={len(members)} checked_IFDs={len(visited)} unique_UUIDs={len(identities)}")
        print("same CSV from first and last entry; final plane lookup equals reverse lookup")
        # Remove only the verifier's temporary copy to exercise incomplete handoffs.
        last.rename(last.with_suffix(".withheld"))
        broken = list(csv.DictReader(io.StringIO(cli(first, expected_status=1))))
        missing = {tuple(int(row[a]) for a in ("z","t","c")) for row in broken if row["status"]=="missing"}
        required_missing = {coord for coord,addr in expected.items() if addr[0] == last_name}
        require(missing == required_missing, "wrong set of holes after withholding one member")
        require(Counter(row["status"] for row in broken) ==
                {"missing": len(missing), "mapped": len(expected)-len(missing)}, "other planes changed status")
        print(f"withheld {last_name}: missing={len(missing)} mapped={len(expected)-len(missing)} exit=1")
        if export is not None:
            # Only a fresh destination may be created, even if it names the input archive.
            with export.open("x", encoding="utf-8", newline="") as out:
                out.write(table)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=SERIES)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--csv", type=Path, help="save verified healthy mapping to a new file")
    args = parser.parse_args()
    verify(args.dataset, args.archive, args.csv)
