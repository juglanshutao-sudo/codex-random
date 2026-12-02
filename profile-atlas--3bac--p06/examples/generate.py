"""Generate a display profile with the system LittleCMS and a clearly altered copy."""
import argparse
from ctypes import CDLL, c_char_p, c_int, c_void_p
from ctypes.util import find_library
from pathlib import Path
import struct


def make_examples(directory):
    library = CDLL(find_library("lcms2") or "liblcms2.so.2")
    library.cmsCreate_sRGBProfile.argtypes = []
    library.cmsCreate_sRGBProfile.restype = c_void_p
    library.cmsSaveProfileToFile.argtypes = [c_void_p, c_char_p]
    library.cmsSaveProfileToFile.restype = c_int
    library.cmsCloseProfile.argtypes = [c_void_p]
    profile = library.cmsCreate_sRGBProfile()
    if not profile:
        raise RuntimeError("LittleCMS could not create a profile")
    try:
        output = directory / "srgb.icc"
        if not library.cmsSaveProfileToFile(profile, bytes(output)):
            raise RuntimeError("LittleCMS could not save the profile")
    finally:
        library.cmsCloseProfile(profile)
    data = bytearray(output.read_bytes())
    entries = {bytes(data[i:i+4]): i for i in range(132, 132+12*struct.unpack_from(">I", data, 128)[0], 12)}
    red = entries[b"rXYZ"]
    base = struct.unpack_from(">I", data, red+4)[0]
    struct.pack_into(">I", data, entries[b"gXYZ"]+4, base+4)
    struct.pack_into(">I", data, entries[b"bXYZ"]+4, len(data)+4)
    (directory / "misaddressed.icc").write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory to receive both profiles")
    destination = parser.parse_args().directory
    destination.mkdir(parents=True, exist_ok=False)
    make_examples(destination)
