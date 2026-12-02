"""Window Proof's numerical kernel. Inputs use DICOM's stored-value domain."""
import math
import numpy as np


def unpack(words, bits, signed):
    code = words.astype(np.int32) & ((1 << bits) - 1)
    if signed:
        sign = 1 << (bits - 1)
        return (code ^ sign) - sign
    return code


def window(values, center, width, function):
    if not math.isfinite(center) or not math.isfinite(width):
        raise ValueError("window center and width must be finite")
    if function == "LINEAR":
        if width < 1:
            raise ValueError("LINEAR requires width >= 1")
        center -= 0.5
        if width == 1:
            return (values > center).astype(float)
        width -= 1.0
    elif function in {"LINEAR_EXACT", "SIGMOID"}:
        if width <= 0:
            raise ValueError(f"{function} requires width > 0")
    else:
        raise ValueError(f"unknown VOI function {function!r}")
    with np.errstate(over="ignore"):
        z = (values - center) / width
        if function == "SIGMOID":
            exp = np.exp(-4.0 * np.abs(z))
            return np.where(z >= 0, 1 / (1 + exp), exp / (1 + exp))
        return np.clip(z + 0.5, 0, 1)


def quantize(unit, invert):
    display = 1.0 - unit if invert else unit
    return np.floor(255.0 * display + 0.5).astype(np.uint8)
