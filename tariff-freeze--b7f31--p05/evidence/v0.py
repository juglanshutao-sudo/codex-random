"""A reproducible probe of archive occurrence identity."""
from io import BytesIO
import hashlib
import tarfile

archive = BytesIO()
with tarfile.open(fileobj=archive, mode="w") as stream:
    for payload in (b"reader", b"editor"):
        member = tarfile.TarInfo("share/roles")
        member.size = len(payload)
        stream.addfile(member, BytesIO(payload))
archive.seek(0)
with tarfile.open(fileobj=archive) as stream:
    for member in stream:
        payload = stream.extractfile(member).read()
        print(member.offset, member.name, hashlib.sha256(payload).hexdigest())
    print("end-offset", stream.offset, "content-by-name", stream.extractfile("share/roles").read().decode())
