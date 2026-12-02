"""Software Heritage's Git-compatible object representation."""
import hashlib


def object_hash(kind, payload):
    header = kind + b" " + str(len(payload)).encode("ascii") + b"\0"
    return hashlib.sha1(header + payload).digest()


def tree_hash(entries):
    # Git compares a directory as if its name ended in slash.
    ordered = sorted(entries, key=lambda item: item[1] + (b"/" if item[0] == b"40000" else b""))
    body = b"".join(mode + b" " + name + b"\0" + oid for mode, name, oid in ordered)
    return object_hash(b"tree", body)
