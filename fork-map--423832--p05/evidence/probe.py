"""V0. Independently print declared ranges from the upstream archive samples."""
import hashlib
from pathlib import Path
import struct
import zipfile

for source in sorted((Path(__file__).resolve().parents[1] / "examples").glob("*.zip")):
    if source.name not in {"file-and-directory.zip", "macosx-file3.zip"}:
        continue
    with zipfile.ZipFile(source) as archive:
        print(source.name, hashlib.sha256(source.read_bytes()).hexdigest())
        for member in archive.namelist():
            if not member.split("/")[-1].startswith("._"):
                continue
            data = archive.read(member)
            count = int.from_bytes(data[24:26], "big")
            print(member, "size", len(data))
            for kind, offset, length in struct.iter_unpack(">III", data[26:26 + count * 12]):
                print(kind, offset, length, hashlib.sha256(data[offset:offset + length]).hexdigest())
