"""Build a labeled calibration image, independent of the runtime reader."""
from pathlib import Path
import struct


def hdu(cards, data=b""):
    cards = [f"{key:<8}= {value:>20}".ljust(80) for key, value in cards]
    bytes_ = ("".join(cards) + "END".ljust(80)).encode("ascii")
    return bytes_ + b" " * (-len(bytes_) % 2880) + data + b"\0" * (-len(data) % 2880)


def image(bitpix, width, height, extra=(), data=b""):
    return hdu([("SIMPLE", "T"), ("BITPIX", str(bitpix)), ("NAXIS", "2"),
                ("NAXIS1", str(width)), ("NAXIS2", str(height)), *extra], data)


def calibration():
    return image(16, 3, 2, [("BSCALE", "2.5D-1"), ("BZERO", "10"),
                            ("BLANK", "-32768"), ("BUNIT", "'adu/s'")],
                 struct.pack(">6h", -4, 0, 4, -32768, 257, -2))


if __name__ == "__main__":
    (Path(__file__).resolve().parents[1] / "samples" / "calibration.fits").write_bytes(calibration())
