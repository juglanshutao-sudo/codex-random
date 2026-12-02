"""Reduce paired DC van der Pauw measurements. Uses only the Python standard library."""
import argparse
import csv
from decimal import Decimal as D, InvalidOperation, localcontext
import json
import re
import sys

COLUMNS = "pair,source,sink,hi,lo,i_pos_A,v_pos_V,i_neg_A,v_neg_V".split(",")
PI = D("3.141592653589793238462643383279502884197169399375105820974944")
ZERO, ONE, TWO = D(0), D(1), D(2)
NAMES = ("A direct", "A reciprocal", "B direct", "B reciprocal")
DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,4})?\Z")


def numeric(raw):
    if len(raw) > 64 or not DECIMAL.fullmatch(raw):
        raise ValueError(f"invalid decimal {raw[:64]!r}")
    value = D(raw)
    if len(value.as_tuple().digits) > 32 or value and abs(value.adjusted()) > 250:
        raise ValueError("use at most 32 significant digits, adjusted exponent -250 to 250")
    return value


def configurations(order):
    a, b, c, d = order
    return ((a,b,d,c), (d,c,a,b), (b,c,a,d), (a,d,b,c))


def orient(labels, configs):
    drive, sense = labels[:2], labels[2:]
    for index, config in enumerate(configs):
        if set(drive) == set(config[:2]) and set(sense) == set(config[2:]):
            return index, (1 if drive == config[:2] else -1), (1 if sense == config[2:] else -1)
    raise ValueError("each row needs four distinct declared contacts with adjacent drive terminals")


def solve(a, b):
    """Return sheet resistance, balancing exp(-x) against 1-exp(-r*x)."""
    with localcontext() as ctx:
        ctx.prec = 90
        return _solve(D(a), D(b))


def _solve(a, b):
    if not a.is_finite() or not b.is_finite() or min(a, b) <= 0:
        raise ValueError("both directional resistances must be positive")
    small, large = sorted((a, b))
    ratio = small / large
    low = TWO.ln()
    # At x >= 1 + log(1/r), exp(-x) <= r/e and 1-exp(-r*x) >= 1-exp(-r).
    high = ONE - ratio.ln()
    for _ in range(210):
        mid = (low + high) / TWO
        z = ratio * mid
        # For tiny z, this expansion has relative error below z^3/24.
        complement = z * (ONE - z / TWO + z*z/6) if z < D("1e-20") else ONE - (-z).exp()
        if (-mid).exp() > complement:
            low = mid
        else:
            high = mid
        if high - low < D("1e-47") * mid:
            break
    return PI * large / ((low + high) / TWO)


def mean(values):
    return sum(values, ZERO) / len(values)


def relative_gap(first, second):
    return 200 * abs(first-second) / (first + second)


def reduce_csv(stream, order, limit):
    if len(order) != 4 or len(set(order)) != 4 or not all(valid_label(x) for x in order):
        raise ValueError("--order requires four distinct nonempty printable perimeter labels")
    if not limit.is_finite() or not ZERO <= limit <= 200:
        raise ValueError("--limit-pct must be between 0 and 200")
    with localcontext() as ctx:
        ctx.prec = 90
        return _reduce(stream, tuple(order), limit)


def valid_label(value):
    return 0 < len(value) <= 64 and value == value.strip() and value.isprintable()


def _reduce(stream, order, limit):
    configs = configurations(order)
    reader = csv.reader(stream, strict=True)
    header = next(reader, [])
    if sorted(header) != sorted(COLUMNS):
        raise ValueError("expected CSV columns " + ",".join(COLUMNS))
    groups = [[] for _ in configs]
    flags = []
    ids = set()
    for cells in reader:
        if not cells:
            continue
        try:
            if len(cells) != len(header):
                raise ValueError("column count differs from header")
            row = dict(zip(header, (v.strip() for v in cells)))
            key = row["pair"]
            if not valid_label(key) or key in ids:
                raise ValueError("pair ID must be unique, printable and 1–64 characters")
            ids.add(key)
            labels = tuple(row[name] for name in COLUMNS[1:5])
            group, drive_sign, sense_sign = orient(labels, configs)
            ip, vp, im, vm = (numeric(row[name]) for name in COLUMNS[5:])
            if not ip > 0 > im:
                raise ValueError("require i_pos_A > 0 and i_neg_A < 0 with fixed leads")
            resistance = drive_sign * sense_sign * (vp-vm) / (ip-im)
            if resistance <= 0:
                raise ValueError("nonpositive oriented slope; check polarity, cyclic order and signal")
            offset = sense_sign * (ip*vm-im*vp) / (ip-im)
            polarity = drive_sign * sense_sign
            r_pos, r_neg = polarity * vp/ip, polarity * vm/im
            reversal_gap = 100 * abs(r_pos-r_neg) / resistance
            if reversal_gap > limit:
                flags.append(f"pair {key} uncorrected reversal gap exceeds limit")
            groups[group].append(dict(pair=key, line=reader.line_num,
                                      resistance_ohm=resistance, offset_V=offset,
                                      r_pos_uncorrected_ohm=r_pos, r_neg_uncorrected_ohm=r_neg,
                                      reversal_gap_pct=reversal_gap))
        except (ValueError, InvalidOperation) as exc:
            raise ValueError(f"CSV line {reader.line_num}: {exc}") from exc
    estimates = []
    for name, config, pairs in zip(NAMES, configs, groups):
        if not pairs:
            raise ValueError(f"missing {name} configuration (source, sink, hi, lo = {config!r})")
        slopes = [p["resistance_ohm"] for p in pairs]
        spread = relative_gap(min(slopes), max(slopes)) if len(slopes) > 1 else None
        if spread is not None and spread > limit:
            flags.append(f"{name} repeat spread exceeds limit")
        estimates.append(dict(name=name, terminals=config, pairs=pairs, repeat_spread_pct=spread,
                              resistance_ohm=mean(slopes)))
    directions = {}
    for direction, estimates_pair in zip(("A","B"), (estimates[:2], estimates[2:])):
        first, second = [config["resistance_ohm"] for config in estimates_pair]
        gap = relative_gap(first, second)
        directions[direction] = dict(resistance_ohm=(first+second)/TWO, reciprocity_gap_pct=gap)
        if gap > limit:
            flags.append(f"{direction} reciprocity gap exceeds limit")
    result = solve(*(v["resistance_ohm"] for v in directions.values()))
    return dict(status="review" if flags else "ok", perimeter=order, limit_pct=limit,
                sheet_ohm_per_square=result, directions=directions, configurations=estimates,
                flags=flags)


def formatted(value):
    if isinstance(value, D):
        return format(value.normalize(), ".17g") if value else "0"
    raise TypeError(f"unsupported value {type(value)}")


def report_text(report):
    status = report["status"].upper()
    print(f"{status}   Sheet resistance estimate  {report['sheet_ohm_per_square']:.10g} ohm/square")
    for direction, item in report["directions"].items():
        print(f"  {direction}  {item['resistance_ohm']:.8g} ohm"
              f"   reciprocity gap {item['reciprocity_gap_pct']:.5g}%")
    print(f"  Review limit {report['limit_pct']:g}%")
    for config in report["configurations"]:
        src, sink, hi, lo = config["terminals"]
        print(f"{config['name']}   I {src} -> {sink}   V({hi}) - V({lo})")
        if config["repeat_spread_pct"] is not None:
            print(f"  Repeat spread {config['repeat_spread_pct']:.5g}%")
        for pair in config["pairs"]:
            print(f"  {pair['pair']}   {pair['resistance_ohm']:.8g} ohm"
                  f"   intercept {pair['offset_V']:.7g} V"
                  f"   raw reversal gap {pair['reversal_gap_pct']:.5g}%")
    for flag in report["flags"]:
        print(f"  Review: {flag}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", help="UTF-8 paired readings CSV")
    parser.add_argument("--order", nargs=4, default=list("ABCD"), metavar=("A","B","C","D"),
                        help="four contact labels in cyclic perimeter order (default A B C D)")
    parser.add_argument("--limit-pct", default="5", metavar="PERCENT",
                        help="flag reciprocity, repeat and raw reversal differences above this percent (default 5)")
    parser.add_argument("--json", action="store_true", help="write JSON report to stdout")
    args = parser.parse_args(argv)
    try:
        with open(args.csv_file, encoding="utf-8-sig", newline="") as stream:
            report = reduce_csv(stream, args.order, numeric(args.limit_pct))
    except (OSError, ValueError, csv.Error, InvalidOperation) as exc:
        print(f"sheet-ohms: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, default=formatted, ensure_ascii=False, indent=2))
    else:
        report_text(report)
    return 1 if report["flags"] else 0


if __name__ == "__main__":
    sys.exit(main())
