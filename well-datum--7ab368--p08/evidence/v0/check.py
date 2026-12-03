"""Check the signed MP correction against both panels of USGS GWPD 3, Fig. 1."""
from decimal import Decimal as D

for label, reading, correction, expected in [
    ("GWPD3 Fig.1A", "5.5", "1.5", "4.0"),
    ("GWPD3 Fig.1B", "5.2", "-1.2", "6.4"),
]:
    depth = D(reading) - D(correction)
    assert depth == D(expected)
    print(f"{label}: {reading} - ({correction}) = {depth} ft below LSD")
