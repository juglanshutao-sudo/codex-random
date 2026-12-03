"""Plain numerals shared by printed questions, keys, and textual proof."""
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_EVEN


def exact(value):
    """Shortest decimal that round-trips the contact supplied by the author."""
    return str(float(value)).removesuffix(".0") if value else "0"


class KeyNumbers:
    def __init__(self,target,ruler):
        smallest_step=min(b-a for a,b in zip(ruler.values,ruler.values[1:]))
        resolution=min(target,smallest_step)/20
        self.quantum=Decimal(1).scaleb(Decimal(str(resolution)).adjusted())
        self.bounds=tuple(Decimal(str(v)) for v in (ruler.values[0],ruler.values[-1]))

    def output(self,value,side="nearest"):
        rounding={"nearest":ROUND_HALF_EVEN,"lower":ROUND_FLOOR,"upper":ROUND_CEILING}[side]
        number=Decimal(str(value)).quantize(self.quantum,rounding=rounding)
        number=max(self.bounds[0],min(self.bounds[1],number))
        return format(number.normalize(),"f") if number else "0"
