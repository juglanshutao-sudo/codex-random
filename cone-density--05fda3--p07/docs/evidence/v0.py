"""Independent paper worksheet oracle. Run from any working directory."""
from decimal import Decimal as D, ROUND_HALF_UP

def q(x, places):
    return x.quantize(D(places), rounding=ROUND_HALF_UP)

for tag, start, end, soil, moisture, reference in [
    ("2204846","16.96","5.35","11.98","8.8","133.0"),
    ("2204843","13.68","6.86","3.91","21.1","102.4")
]:
    total = D(start) - D(end)
    v = (total - D("3.66")) / D("96.4")
    wrong = total / D("96.4")
    wet = D(soil) / v
    sheet_v = q(v, ".0001")
    sheet_wet = q(D(soil) / sheet_v, ".1")
    sheet_dry = q(sheet_wet / (1 + D(moisture)/100), ".1")
    print(tag, "unrounded V/wet", round(v,8),round(wet,5),
          "no-cone V",round(wrong,5), "sheet V/wet/dry/percent",
          sheet_v,sheet_wet,sheet_dry,q(sheet_dry*100/D(reference),"1"))
