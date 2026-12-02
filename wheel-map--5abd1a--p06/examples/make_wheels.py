"""Generate reproducible, miniature, inert wheel payloads for WheelMap."""
import argparse
import base64
import csv
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED


def make(directory, dist, payloads, *, pure=True, alter=None, algorithm="sha256"):
    stem = dist + "-1.0"
    dist_info = stem + ".dist-info/"
    files = dict(payloads)
    files[dist_info + "WHEEL"] = (f"Wheel-Version: 1.0\nGenerator: wheelmap-fixture\n"
                                 f"Root-Is-Purelib: {str(pure).lower()}\nTag: py3-none-any\n").encode()
    files[dist_info + "METADATA"] = f"Metadata-Version: 2.1\nName: {dist}\nVersion: 1.0\n".encode()
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    for name, data in sorted(files.items()):
        value = base64.urlsafe_b64encode(hashlib.new(algorithm, data).digest()).decode().rstrip("=")
        writer.writerow([name, algorithm + "=" + value, len(data)])
    record = dist_info + "RECORD"
    writer.writerow([record, "", ""])
    files[record] = output.getvalue().encode()
    if alter:
        alter(files, record)
    wheel = directory / (stem + "-py3-none-any.whl")
    with ZipFile(wheel, "w") as archive:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED)
    return wheel


def examples(directory):
    directory.mkdir(parents=True, exist_ok=True)
    a = make(directory, "atlas", {"shared/units.txt": b"metres\n", "shared/license.txt": b"demo\n"})
    b = make(directory, "beacon", {"beacon-1.0.data/purelib/shared/units.txt": b"feet\n",
                                    "beacon-1.0.data/purelib/shared/license.txt": b"demo\n"})
    def change(files, record):
        files["calibration.csv"] = b"v2\n"
    c = make(directory, "drift", {"calibration.csv": b"v1\n"}, alter=change)
    return a, b, c


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    for item in examples(parser.parse_args().directory):
        print(item)
