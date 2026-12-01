"""Trace binary minifloat rounding with integer division and exact rationals."""
import argparse
import json
import operator
import re
from dataclasses import dataclass
from fractions import Fraction

MODES = ("even", "zero", "up", "down")
OPS = {"add": operator.add, "sub": operator.sub, "mul": operator.mul, "div": operator.truediv}


@dataclass(frozen=True)
class Format:
    name: str
    e: int
    m: int

    @property
    def bias(self):
        return (1 << (self.e - 1)) - 1

    @property
    def inf(self):
        return ((1 << self.e) - 1) << self.m

    @property
    def sign(self):
        return 1 << (self.e + self.m)

    @property
    def nan(self):
        return self.inf + (1 << (self.m - 1))


E5M2 = Format("e5m2", 5, 2)
TOY4 = Format("toy4", 2, 1)
FORMATS = {f.name: f for f in (E5M2, TOY4)}


def power(n):
    return Fraction(2) ** n


def describe(f, raw):
    if not 0 <= raw < 2 * f.sign:
        raise ValueError(f"expected a {1 + f.e + f.m}-bit word")
    neg = bool(raw & f.sign)
    exp, mant = divmod(raw % f.sign, 1 << f.m)
    if exp == (1 << f.e) - 1:
        kind = "nan" if mant else "infinity"
        value = "nan" if mant else ("-inf" if neg else "inf")
    else:
        kind = "normal" if exp else ("subnormal" if mant else "zero")
        significand = mant + ((1 << f.m) if exp else 0)
        magnitude = significand * power(max(exp, 1) - f.bias - f.m)
        value = ("-" if neg else "") + str(magnitude)
    return dict(raw=raw, bits=f"{raw:0{1 + f.e + f.m}b}", sign=int(neg),
                exponent=exp, fraction=mant, kind=kind, value=value)


def neighbors(f, raw):
    mag = raw % f.sign
    if mag > f.inf:
        return [None, None]
    if mag == 0:
        codes = [f.sign + 1, 1]
    elif raw & f.sign:
        codes = [None if mag == f.inf else raw + 1, raw - 1]
    else:
        codes = [raw - 1, None if mag == f.inf else raw + 1]
    return [describe(f, x) if x is not None else None for x in codes]


def parse_bits(f, text):
    if re.fullmatch(r'0[xX][0-9a-fA-F]+|0[bB][01]+', text):
        raw = int(text, 0)
    elif re.fullmatch(r'[01]{' + str(f.e + f.m + 1) + r'}', text):
        raw = int(text, 2)
    else:
        raise ValueError("use 0x hexadecimal, 0b binary or a full-width binary word")
    describe(f, raw)
    return raw


def finite(f, x, neg, mode):
    """Quantize a magnitude. Track the grid *before* limiting the exponent."""
    if mode not in MODES:
        raise ValueError("unknown rounding mode")
    sign = f.sign if neg else 0
    signed = -x if neg else x
    n, d = x.as_integer_ratio()
    exponent = n.bit_length() - d.bit_length()
    if x < power(exponent):
        exponent -= 1
    exponent = max(exponent, 1 - f.bias) if n else 1 - f.bias
    unit = power(exponent - f.m)
    a, b = (x / unit).as_integer_ratio()
    q, r = divmod(a, b)
    half = bool(r and 2*r == b)
    outward = (mode == "up" and not neg) or (mode == "down" and neg)
    increment = bool(r and (outward or (mode == "even" and (2*r > b or (half and q % 2)))))
    # Consecutive grid coefficients map to consecutive bit patterns, including
    # the carry into a new exponent. Subnormals share the first normal's unit.
    base = (exponent + f.bias - 1) << f.m
    lower = base + q
    upper = lower + int(bool(r))
    rounded = lower + int(increment)
    overflow = rounded >= f.inf
    to_infinity = mode == "even" or outward
    code = (f.inf if to_infinity else f.inf - 1) if overflow else rounded
    result = describe(f, sign | code)
    lower = min(lower, f.inf - 1)
    upper = min(upper, f.inf)
    pair = [upper, lower] if neg else [lower, upper]
    bracket = [describe(f, sign | c) for c in pair]
    finite_result = result["kind"] != "infinity"
    error = Fraction(result["value"]) - signed if finite_result else None
    beyond = x > Fraction(describe(f, f.inf - 1)["value"])
    return dict(exact=("-0" if neg and not x else str(signed)), mode=mode,
                bracket=bracket, result=result, error=None if error is None else str(error),
                grid=dict(unit=str(unit), quotient=q, remainder=r, denominator=b,
                          increment=increment, half_on_grid=half),
                tie=half and (not beyond or x == power(f.bias + 1) - power(f.bias - f.m - 1)),
                virtual_successor=str((-1 if neg else 1) * power(f.bias + 1)) if beyond else None,
                beyond_finite_range=beyond, overflow=overflow,
                tiny_inexact_after=bool(error and result["kind"] in ("zero", "subnormal")))


def special(f, raw, reason, mode):
    return dict(exact=None, mode=mode, reason=reason, result=describe(f, raw),
                bracket=None, error=None, grid=None, tie=False, overflow=False)


def convert(f, text, mode):
    text = text.lower().strip()
    neg = text.startswith("-")
    if text in ("nan", "+nan", "-nan"):
        return special(f, f.nan, "canonical-nan", mode)
    if text in ("inf", "+inf", "-inf", "infinity", "+infinity", "-infinity"):
        return special(f, f.inf | (f.sign if neg else 0), "infinity-input", mode)
    if len(text) > 256 or not re.fullmatch(
        r'[+-]?(?:[0-9]+/[0-9]+|(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:e[+-]?[0-9]+)?)', text):
        raise ValueError("expected decimal, fraction, inf or nan (at most 256 characters)")
    if "e" in text and abs(int(text.split("e")[1])) > 512:
        raise ValueError("decimal exponent must be between -512 and 512")
    try:
        x = Fraction(text)
    except ZeroDivisionError as exc:
        raise ValueError("fraction denominator must be positive") from exc
    return finite(f, abs(x), neg, mode)


def calculate(f, op, left, right, mode):
    a, b = describe(f, left), describe(f, right)
    if "nan" in (a["kind"], b["kind"]):
        return special(f, f.nan, "nan-operand", mode)
    sa, sb = bool(a["sign"]), bool(b["sign"])
    ia, ib = a["kind"] == "infinity", b["kind"] == "infinity"
    za, zb = a["kind"] == "zero", b["kind"] == "zero"
    neg = sa != sb
    if op in ("add", "sub"):
        sb ^= op == "sub"
        if ia and ib and sa != sb:
            return special(f, f.nan, "invalid-opposite-infinities", mode)
        if ia or ib:
            return special(f, f.inf | (f.sign if (sa if ia else sb) else 0), "infinite-sum", mode)
        neg = sa if sa == sb else mode == "down"
    elif op == "mul":
        if (ia and zb) or (ib and za):
            return special(f, f.nan, "invalid-zero-times-infinity", mode)
        if ia or ib:
            return special(f, f.inf | (f.sign if neg else 0), "infinite-product", mode)
    elif op == "div":
        if (za and zb) or (ia and ib):
            return special(f, f.nan, "invalid-indeterminate-quotient", mode)
        if ia or zb:
            return special(f, f.inf | (f.sign if neg else 0),
                           "infinite-dividend" if ia else "division-by-zero", mode)
        if ib:
            return special(f, f.sign if neg else 0, "infinite-divisor", mode)
    value = OPS[op](Fraction(a["value"]), Fraction(b["value"]))
    return finite(f, abs(value), value < 0 if value else neg, mode)


def operand(f, text, mode):
    if text.lower().startswith(("0b", "0x")):
        return {"result": describe(f, parse_bits(f, text)), "source": "bits"}
    return convert(f, text, mode)


def trace_operation(f, op, a, b, mode):
    """Quantize both operands, then distinguish propagated input error from local rounding."""
    operands = [operand(f, text, mode) for text in (a, b)]
    for item, text in zip(operands, (a, b)):
        item["input"] = text
    left, right = (item["result"] for item in operands)
    cert = calculate(f, op, left["raw"], right["raw"], mode)

    # An explicit raw word is exact at its decoded value. A decimal retains its
    # original rational even if quantizing it overflows.
    original = [item.get("exact", item["result"]["value"]) for item in operands]
    ideal = None
    reason = None
    if any(value in (None, "inf", "-inf", "nan") for value in original):
        reason = "nonfinite-source"
    else:
        x, y = map(Fraction, original)
        if op == "div" and y == 0:
            reason = "zero-source-divisor"
        else:
            ideal = OPS[op](x, y)
    if reason is None:
        if left["kind"] in ("nan", "infinity") or right["kind"] in ("nan", "infinity"):
            reason = "nonfinite-stored-operand"
        elif op == "div" and right["kind"] == "zero":
            reason = "zero-stored-divisor"
        elif cert["result"]["kind"] in ("nan", "infinity"):
            reason = "nonfinite-result"

    intermediate = Fraction(cert["exact"]) if cert["exact"] is not None else None
    final = cert["result"]["value"] if cert["result"]["kind"] not in ("infinity", "nan") else None

    def difference(later, earlier):
        return None if later is None or earlier is None else str(Fraction(later) - earlier)

    cert.update(operation=op, operands=operands, budget={
        "status": "partial" if reason else "complete", "reason": reason,
        "ideal": str(ideal) if ideal is not None else None,
        "on_stored": cert["exact"], "final": final,
        "input_delta": difference(intermediate, ideal),
        "rounding_delta": difference(final, intermediate),
        "total": difference(final, ideal),
    })
    return cert


def main():
    cli = argparse.ArgumentParser(description="Trace one rounding or compare four modes side by side.")
    cli.add_argument("--format", choices=FORMATS, default="e5m2")
    cli.add_argument("--mode", choices=(*MODES, "all"), default="even")
    cli.add_argument("--json", action="store_true", help="complete machine-readable certificates")
    sub = cli.add_subparsers(dest="action", required=True)
    sub.add_parser("encode", help="round a decimal or p/q").add_argument("value")
    sub.add_parser("decode", help="inspect a raw word and its numerical neighbors").add_argument("bits")
    calc = sub.add_parser("calc", help="quantize decimal operands, then compute on stored values")
    calc.add_argument("op", choices=OPS)
    calc.add_argument("a")
    calc.add_argument("b")
    args = cli.parse_args()
    f = FORMATS[args.format]
    try:
        if args.action == "decode":
            raw = parse_bits(f, args.bits)
            output = dict(format=f.name, result=describe(f, raw), neighbors=neighbors(f, raw))
        else:
            traces = []
            for mode in MODES if args.mode == "all" else (args.mode,):
                if args.action == "encode":
                    cert = convert(f, args.value, mode)
                else:
                    cert = trace_operation(f, args.op, args.a, args.b, mode)
                traces.append(cert)
            output = dict(format=f.name, traces=traces)
    except ValueError as exc:
        cli.error(str(exc))
    if args.json:
        print(json.dumps(output, indent=2, ensure_ascii=False))
    elif args.action == "decode":
        d = output["result"]
        print(f"{f.name}  {d['bits']} = {d['value']}  ({d['kind']})")
        print(f"sign {d['sign']}   biased exponent {d['exponent']}   fraction field {d['fraction']}")
        print("numeric neighbors:", " / ".join(x["value"] if x else "—" for x in output["neighbors"]))
    else:
        print(f"{f.name}   mode   exact → stored   [bits]   candidate interval   signed error")
        for c in traces:
            if "operands" in c:
                print("  operands:", ", ".join(f"{o['result']['bits']}={o['result']['value']}" for o in c["operands"]))
            pair = " … ".join(x["value"] for x in c["bracket"]) if c["bracket"] else "—"
            print(f"  {c['mode']:5}  {c['exact'] if c['exact'] is not None else c['reason']} → "
                  f"{c['result']['value']}   [{c['result']['bits']}]   {pair}   Δ={c['error'] or '—'}")
            if "budget" in c:
                budget = c["budget"]
                print(f"         ideal={budget['ideal'] or '—'}   input Δ={budget['input_delta'] or '—'}"
                      f"   final rounding Δ={budget['rounding_delta'] or '—'}   total Δ={budget['total'] or '—'}")
                if budget["reason"]:
                    print("         partial error budget:", budget["reason"])
            if c["grid"]:
                g = c["grid"]
                print(f"         |x|/unit = {g['quotient']} + {g['remainder']}/{g['denominator']}; "
                      f"unit={g['unit']}, increment={g['increment']}, tie={c['tie']}, overflow={c['overflow']}")
                if c["virtual_successor"]:
                    print("         first value beyond finite range on extended grid:", c["virtual_successor"])


if __name__ == "__main__":
    main()
