"""Read portable typed manifests and reproduce their allocation without source media."""
import json
import re
from pathlib import PureWindowsPath

from pcm import Invalid, SECTOR
from sheet import POLICIES, Track, allocate


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Invalid(f"duplicate manifest key {key!r}")
        result[key] = value
    return result


def integer(value, field, minimum=0):
    if type(value) is not int or value < minimum:
        raise Invalid(f"manifest {field} must be an integer >= {minimum}")
    return value


def objects(data, key):
    rows = data.get(key)
    if not isinstance(rows, list) or not rows or any(not isinstance(row, dict) for row in rows):
        raise Invalid(f"invalid manifest {key}")
    return rows


def same_json(expected, actual):
    # JSON booleans and decimal numbers have distinct tokens, even when Python
    # numeric equality treats true, 1 and 1.0 alike. Object order is immaterial.
    return json.dumps(expected, sort_keys=True) == json.dumps(actual, sort_keys=True)


def checked_manifest(directory):
    path = directory / "manifest.json"
    if path.is_symlink() or not path.is_file():
        raise Invalid("manifest.json must be a regular delivery file")
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if not isinstance(data, dict) or data.get("format") != "index00/1" or data.get("policy") not in POLICIES:
        raise Invalid("unrecognized delivery manifest")
    declared = data.get("sources")
    if not isinstance(declared, dict) or not declared:
        raise Invalid("missing manifest source inventory")
    for name, count in declared.items():
        parts = PureWindowsPath(name)
        if not parts.parts or parts.anchor or ".." in parts.parts:
            raise Invalid(f"invalid source name {name!r}")
        integer(count, f"sources[{name!r}]", 1)

    # All FILEs have at least one mark. Take their order from the marker array,
    # because JSON object member ordering carries no archival meaning.
    lengths, tracks = {}, []
    for mark in objects(data, "indices"):
        n = integer(mark.get("track"), "indices.track", 1)
        if not tracks or tracks[-1].number != n:
            if n != len(tracks)+1 or n > 99:
                raise Invalid("nonconsecutive tracks in manifest indices")
            tracks.append(Track(n))
        marks = tracks[-1].marks
        ix = integer(mark.get("index"), "indices.index")
        if ix > 1 or (marks and ix <= marks[-1][0]):
            raise Invalid("unexpected or duplicate index")
        source = mark.get("source")
        if not isinstance(source, str) or source not in declared:
            raise Invalid("index references undeclared source")
        lengths[source] = declared[source]
        local = integer(mark.get("source_frame"), "indices.source_frame")
        if local >= lengths[source] or local % SECTOR:
            raise Invalid("index outside source or off sector boundary")
        marks.append((ix, source, local))
    if lengths.keys() != declared.keys():
        raise Invalid("source without index in manifest")

    for row in objects(data, "spans"):
        if row.get("role") == "synthetic-pregap":
            track = integer(row.get("track"), "spans.track", 1)
            length = integer(row.get("frames"), "spans.frames", 1)
            if track > len(tracks) or length % SECTOR or tracks[track-1].pregap:
                raise Invalid("invalid synthetic pregap")
            tracks[track-1].pregap = length

    ledger = allocate(lengths, tracks, data["policy"])
    if set(data) != set(ledger) | {"pcm_sha256", "output_sha256"}:
        raise Invalid("unexpected or missing manifest fields")
    for key, value in ledger.items():
        if not same_json(value, data[key]):
            raise Invalid(f"manifest {key} disagrees with canonical allocation or field types")

    hashes = data["output_sha256"]
    if not isinstance(hashes, dict) or hashes.keys() != ledger["output_frames"].keys():
        raise Invalid("invalid output hash inventory")
    for digest in [data["pcm_sha256"], *hashes.values()]:
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise Invalid("invalid SHA-256")
    return data
