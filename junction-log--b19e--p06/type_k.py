"""ITS-90 Type K reference function, NIST Monograph 175, table 7.3.1.

Input degrees Celsius, public outputs millivolts. The published coefficients
below generate microvolts relative to an ice reference junction.
"""

import math

MIN_C = -270.0
MAX_C = 1372.0
NEGATIVE = (
    0.0, 3.9450128025e1, 2.3622373598e-2, -3.2858906784e-4,
    -4.9904828777e-6, -6.7509059173e-8, -5.7410327428e-10,
    -3.1088872894e-12, -1.0451609365e-14, -1.9889266878e-17,
    -1.6322697486e-20,
)
POSITIVE = (
    -1.7600413686e1, 3.8921204975e1, 1.8558770032e-2, -9.9457592874e-5,
    3.1840945719e-7, -5.6072844889e-10, 5.6075059059e-13,
    -3.2020720003e-16, 9.7151147152e-20, -1.2104721275e-23,
)


def emf_mv(celsius):
    """Thermoelectric EMF in mV over the full closed Type K domain."""
    if not MIN_C <= celsius <= MAX_C:
        raise ValueError("temperature is outside the Type K domain [-270, 1372] °C")
    coefficients = NEGATIVE if celsius <= 0 else POSITIVE
    uv = 0.0
    for coefficient in reversed(coefficients):
        uv = uv * celsius + coefficient
    if celsius > 0:
        uv += 118.5976 * math.exp(-1.183432e-4 * (celsius - 126.9686) ** 2)
    return uv / 1000.0


MIN_MV = emf_mv(MIN_C)
MAX_MV = emf_mv(MAX_C)


def inverse_c(millivolts):
    """Invert the increasing reference function without extrapolating."""
    if not MIN_MV <= millivolts <= MAX_MV:
        raise ValueError(f"compensated EMF outside [{MIN_MV:.12g}, {MAX_MV:.12g}] mV")
    if millivolts in (MIN_MV, 0.0, MAX_MV):
        return {MIN_MV: MIN_C, 0.0: 0.0, MAX_MV: MAX_C}[millivolts]
    low, high = (MIN_C, 0.0) if millivolts < 0 else (0.0, MAX_C)
    while high - low > 1e-9:
        mid = (high + low) / 2
        if emf_mv(mid) < millivolts:
            low = mid
        else:
            high = mid
    return (high + low) / 2
