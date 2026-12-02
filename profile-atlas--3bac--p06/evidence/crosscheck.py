"""Use the installed LittleCMS ABI to compare raw directory values to the Atlas walk."""
import ctypes as c
from ctypes.util import find_library
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from profile_atlas import inspect


def main(path):
    lib = c.CDLL(find_library("lcms2") or "liblcms2.so.2")
    handle, u32, ptr = c.c_void_p, c.c_uint32, c.c_void_p
    for name, args, result in [
        ("cmsOpenProfileFromFile", [c.c_char_p, c.c_char_p], handle),
        ("cmsGetTagCount", [handle], c.c_int32),
        ("cmsGetTagSignature", [handle, u32], u32),
        ("cmsTagLinkedTo", [handle, u32], u32),
        ("cmsReadRawTag", [handle, u32, ptr, u32], u32),
        ("cmsCloseProfile", [handle], c.c_int),
        ("cmsGetEncodedCMMversion", [], c.c_int)
    ]:
        fn = getattr(lib, name)
        fn.argtypes, fn.restype = args, result
    profile = lib.cmsOpenProfileFromFile(bytes(path), b"r")
    if not profile:
        raise ValueError(f"LittleCMS cannot read {path.name}")
    try:
        data = path.read_bytes()
        r = inspect(data)
        n = lib.cmsGetTagCount(profile)
        if n != len(r["tags"]):
            raise AssertionError("tag counts differ")
        links = []
        sig_to_block = {t["signature"]: t["block"] for t in r["tags"]}
        for row in r["tags"]:
            sig = lib.cmsGetTagSignature(profile, row["index"])
            if sig.to_bytes(4, "big") != row["signature"].encode("ascii"):
                raise AssertionError("tag names differ")
            size = lib.cmsReadRawTag(profile, sig, None, 0)
            buf = c.create_string_buffer(size)
            actual = lib.cmsReadRawTag(profile, sig, buf, size)
            if actual != size or size != row["length"] or buf.raw != data[row["start"]:row["end"]]:
                raise AssertionError(f"raw bytes differ for {row['signature']}")
            link = lib.cmsTagLinkedTo(profile, sig)
            if link:
                target = link.to_bytes(4, "big").decode("ascii")
                if sig_to_block[target] != row["block"]:
                    raise AssertionError("linked tags map to different blocks")
                links.append(f"{row['signature']}->{target}")
        print(f"{path.name}: {n} raw payloads match LittleCMS {lib.cmsGetEncodedCMMversion()},"
              f" links {', '.join(links) or 'none'}, Atlas findings {len(r['diagnostics'])}")
    finally:
        lib.cmsCloseProfile(profile)


if __name__ == "__main__":
    for path in sys.argv[1:] or [ROOT / "examples/srgb.icc"]:
        main(Path(path))
