"""Compare archived RECORD rows to actual bytes of the interpreter's bundled pip."""
import base64
import csv
import hashlib
import io
import pathlib
import sysconfig
import zipfile

wheel = next(pathlib.Path(sysconfig.get_path("stdlib")).glob("ensurepip/_bundled/pip-*.whl"))
with zipfile.ZipFile(wheel) as archive:
    record = next(name for name in archive.namelist() if name.endswith(".dist-info/RECORD"))
    rows = list(csv.reader(io.StringIO(archive.read(record).decode())))
    checked = 0
    for name, tag, size in rows:
        if not tag:
            assert name == record
            continue
        algorithm, expected = tag.split("=", 1)
        contents = archive.read(name)
        digest = base64.urlsafe_b64encode(hashlib.new(algorithm, contents).digest()).decode().rstrip("=")
        assert len(contents) == int(size) and digest == expected, name
        checked += 1
    print(wheel.name, len(rows), "rows,", checked, "verified.")
    print("Wheel sha256", hashlib.sha256(wheel.read_bytes()).hexdigest())
    print(next(line for line in archive.read(record.rsplit("/", 1)[0] + "/WHEEL").decode().splitlines()
               if line.startswith("Root-Is-Purelib")))
