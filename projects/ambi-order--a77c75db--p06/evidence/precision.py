"""Reproduce near-half-LSB examples where binary64 loses the rounding decision."""
from decimal import Decimal, localcontext
import json

with localcontext() as context:
    context.prec = 80
    root = Decimal(2).sqrt()
    examples = []
    for convention, sample, gain in (("fuma", 46611179, root), ("ambix", 93222358, 1/root)):
        exact = Decimal(sample) * gain
        oracle, binary64 = round(exact), round(sample * float(gain))
        examples.append({"from": convention, "w": sample, "ideal_w": str(exact),
                         "decimal_round": oracle, "float_round": binary64})
        assert oracle == 65918161 and binary64 == 65918162
    print(json.dumps(examples, indent=2))
