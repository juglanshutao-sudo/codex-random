"""Portable edit recipes with byte-verified copies of every uncut input layer."""
import gzip
import hashlib
import json
from pathlib import Path
import re

import deep

FORMAT = "depth-seams-session/1"


def asset_name(record):
    if not isinstance(record, dict):
        raise ValueError("session source entry must be an object")
    digest = record.get("sha256")
    encoding = record.get("encoding")
    name = record.get("name")
    if not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError("session source needs a SHA-256 digest")
    if encoding not in ("json", "json.gz") or not isinstance(name, str):
        raise ValueError("invalid session source encoding or name")
    return digest+"."+encoding


def preserve(path, dest, previous=None):
    path = Path(path)
    payload = path.read_bytes()
    if previous is None and path.name in ("merged.deep.json","merged.deep.json.gz"):
        raw = gzip.decompress(payload) if path.suffix == ".gz" else payload
        header = json.loads(raw)
        if isinstance(header, dict) and header.get("format") == deep.FORMAT and "product" not in header:
            raise ValueError("legacy merged export has no holdout history; compose its original layers "
                             "and keep the resulting session for editing")
    digest = hashlib.sha256(payload).hexdigest()
    if previous is not None:
        if previous["sha256"] != digest:
            raise ValueError(f"source verification failed for {previous['name']}: SHA-256 mismatch")
        record = previous
    else:
        record = dict(name=path.name, sha256=digest,
                      encoding="json.gz" if path.suffix==".gz" else "json")
    stored = dest/asset_name(record)
    if not stored.exists():
        stored.write_bytes(payload)
    return record, stored


def load(path):
    path = Path(path)
    if path.is_dir():
        path = path/"session.json"
    data = json.loads(path.read_text(encoding="utf8"))
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise ValueError(f"{path}: expected {FORMAT}")
    for role in ("inputs","holdouts"):
        if not isinstance(data.get(role), list):
            raise ValueError(f"invalid session {role}")
        for record in data[role]:
            asset_name(record)
    if not data["inputs"]:
        raise ValueError("session has no source layers")
    moves = data.get("moves")
    if not isinstance(moves, dict):
        raise ValueError("session moves must be an object")
    for sid, dz in moves.items():
        deep.source_id(sid)
        deep.finite(dz,"session shift")
    return path.parent, data


def stage(out, source_paths, holdout_paths, base=None):
    dest=out/"sources"
    dest.mkdir()
    data=dict(format=FORMAT,inputs=[],holdouts=[],moves={})
    staged={}
    for role, extra in (("inputs",source_paths),("holdouts",holdout_paths)):
        pairs=[]
        if base is not None:
            root, recipe=base
            data["moves"]=recipe["moves"].copy()
            pairs.extend((root/"sources"/asset_name(r),r) for r in recipe[role])
        pairs.extend((path,None) for path in extra)
        staged[role]=[]
        for path, previous in pairs:
            record,stored=preserve(path,dest,previous)
            data[role].append(record)
            staged[role].append(stored)
    return data,staged


def verified_paths(root, recipe):
    result = {}
    for role in ("inputs","holdouts"):
        result[role] = []
        for r in recipe[role]:
            path = root/"sources"/asset_name(r)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != r["sha256"]:
                raise ValueError(f"source verification failed for {r['name']}: SHA-256 mismatch")
            result[role].append(path)
    return result
