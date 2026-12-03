"""Exercise optional context declarations through the published CLI."""
from verify import CITATION, HERE, invoke


def check():
    snap = "swh:1:snp:" + "a" * 40
    cases = [
        (";visit=typo", 1, None, "invalid_snapshot_id"),
        (";visit=" + snap, 1, None, "ignored_without_origin"),
        (";origin=https://example.org/a%20b;visit=" + snap, 0, "unverified_declaration", "unverified_declaration"),
        (";origin=https://example.org;visit=" + snap.replace("snp", "cnt"), 1, "unverified_declaration", "invalid_snapshot_id"),
        (";origin=typo;visit=" + snap, 1, "invalid_uri", "invalid_origin_context"),
        (";origin=https://", 1, "invalid_uri", None),
        (";origin=https://host/%ZZ", 1, "invalid_uri", None),
        (";origin=https://bad host/a", 1, "invalid_uri", None),
        (";origin=file:///tmp/paper", 0, "unverified_declaration", None),
        (";origin=urn:example:paper", 0, "unverified_declaration", None),
    ]
    for suffix, code, origin, visit in cases:
        r = invoke(HERE / "example/source", CITATION + suffix, code)
        assert r["local_verdict"] == "verified" and r["lines"]["excerpt"]
        got = [r["declarations"].get(k, {}).get("status") for k in ("origin", "visit")]
        assert got == [origin, visit], (r, got)
        print(suffix, "| exit", code, "|", r["verdict"], "| local", r["local_verdict"], "|", *got)


if __name__ == "__main__":
    check()
