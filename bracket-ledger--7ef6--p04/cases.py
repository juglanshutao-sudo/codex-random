"""Original, deterministic workloads with independent Decimal reference roots."""
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import product
from typing import Callable

D = Decimal


@dataclass
class Case:
    id: str
    family: str
    group: str
    lo: float
    hi: float
    root: Decimal
    function: Callable[[float], float]


def workloads():
    cases = []
    with localcontext() as ctx:
        ctx.prec = 100
        for family, shift_text, scale_text in product(
            ("affine", "quadratic", "exp"), ("-3", "0.125", "17.75"), ("0.01", "1", "100")
        ):
            shift, scale = D(shift_text), D(scale_text)
            upper = 1 if family == "affine" else 2
            root_t = {"affine": D(1)/3, "quadratic": D(2).sqrt(), "exp": D(2).ln()}[family]

            def evaluate(x, name=family, offset=Fraction(shift), unit=Fraction(scale)):
                t = (Fraction.from_float(x)-offset)/unit
                if name == "affine":
                    return float(t - Fraction(1,3))
                if name == "quadratic":
                    return float(t*t - 2)
                with localcontext() as c:
                    c.prec = 90
                    return float((D(t.numerator)/D(t.denominator)).exp()-2)

            cases.append(Case(f"{family}_{shift_text}_{scale_text}", family, "primary",
                              float(shift), float(shift+scale*upper), shift+scale*root_t, evaluate))

        cases.extend([
            Case("flat_seventh", "flat", "challenge", 0., 2., D(1)/3,
                 lambda x: float((3*Fraction.from_float(x)-1)**7)),
            Case("endpoint_left", "endpoint", "challenge", 0., 2., D(0), lambda x:x),
            Case("endpoint_right", "endpoint", "challenge", 0., 2., D(2), lambda x:x-2),
            Case("dyadic_interior", "interior", "challenge", 0., 2., D(1), lambda x:x-1),
        ])
    return cases
