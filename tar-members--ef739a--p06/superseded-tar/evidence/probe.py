"""Check whether tarfile exposes historical bodies without extracting to disk."""
import hashlib
import io
import tarfile

archive = io.BytesIO()
with tarfile.open(fileobj=archive, mode='w:gz') as writer:
    for body in [b'monday', b'tuesday']:
        entry = tarfile.TarInfo('bulletin.txt')
        entry.size = len(body)
        writer.addfile(entry, io.BytesIO(body))
archive.seek(0)
with tarfile.open(fileobj=archive, mode='r|gz') as reader:
    bodies = []
    for number, member in enumerate(reader, 1):
        with reader.extractfile(member) as body:
            data = body.read()
        bodies.append(data)
        print(number, member.name, len(data), hashlib.sha256(data).hexdigest())
assert bodies == [b'monday', b'tuesday']
