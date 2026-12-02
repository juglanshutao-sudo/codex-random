"""Prototype the hard case with original bytes, duplicate labels and a digest alias."""
import hashlib
import io
import json
import zipfile
import zlib


def fingerprint(data):
    return len(data), f"{zlib.crc32(data):08x}", hashlib.sha1(data).hexdigest()


def archive(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as out:
        for key, data in members.items():
            out.writestr(key, data)
    buf.seek(0)
    return zipfile.ZipFile(buf)


expected = fingerprint(b"original blue chip")
hits, rejected = [], []
with archive({"blue.u1": b"original grey chip"}) as child, archive(
    {"red-label.u4": b"original blue chip"}
) as parent:
    for source, z in (("child", child), ("parent", parent)):
        for info in z.infolist():
            actual = fingerprint(z.read(info))
            if actual == expected:
                hits.append([source, info.filename, actual])
            elif info.filename == "blue.u1":
                rejected.append([source, info.filename, actual])
assert [h[:2] for h in hits] == [["parent", "red-label.u4"]]
assert [h[:2] for h in rejected] == [["child", "blue.u1"]]
print(json.dumps({"wanted": "blue.u1", "expected": expected, "found": hits,
                  "rejected_name_matches": rejected}, indent=2))
