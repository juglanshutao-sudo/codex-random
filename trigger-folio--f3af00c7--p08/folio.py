"""Trigger-window exchange for 1999 ASCII COMTRADE. Python 3.10+."""
import argparse
import csv
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, localcontext
from fractions import Fraction
from exchange import digest, seal
import json
from pathlib import Path
import shutil
import sys
import tempfile

F = Fraction


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decimal(value):
    if value is None:
        return ""
    with localcontext() as context:
        context.prec = 30
        return format(Decimal(value.numerator) / Decimal(value.denominator), "f")


def records(source):
    data = source.read_bytes() if isinstance(source, Path) else source
    contents = data.decode("utf-8-sig").rstrip(" \t\r\n\x1a")
    return [[part.strip() for part in row] for row in csv.reader(contents.splitlines()) if row]


def stamp(row):
    value = ",".join(row)
    for form in ("%d/%m/%Y,%H:%M:%S.%f", "%d/%m/%Y,%H:%M:%S"):
        try:
            return datetime.strptime(value, form)
        except ValueError:
            pass
    raise ValueError(f"unsupported CFG date or time: {value}")


@dataclass
class Config:
    station: str
    device: str
    analog: list
    digital: list
    rates: list
    end: int
    start: datetime
    trigger: datetime
    mult: Fraction

    @property
    def trigger_ms(self):
        delta = self.trigger - self.start
        return F(delta.days * 86400000 + delta.seconds * 1000) + F(delta.microseconds, 1000)


def parse_cfg(path):
    rows = iter(records(path))

    def row(size):
        values = next(rows, None)
        require(values is not None and len(values) == size, f"CFG expected row with {size} fields, got {values}")
        return values

    station, device, revision = row(3)
    require(revision == "1999", "requires COMTRADE revision 1999")
    total, na, nd = row(3)
    require(na.endswith("A") and nd.endswith("D"), "invalid CFG channel count labels")
    na, nd = int(na[:-1]), int(nd[:-1])
    require(na >= 0 and nd >= 0 and int(total) == na + nd > 0, "CFG channel count mismatch")
    analog, digital = [], []
    for i in range(1, na + 1):
        idx, name, phase, circuit, unit, gain, bias, skew, low, high, primary, secondary, side = row(13)
        require(int(idx) == i and side.upper() in ("P", "S"), "invalid analog channel index or side")
        require(F(low) <= F(high), f"CFG channel A{i}: inverted raw range")
        analog.append(dict(key=f"A{i}", name=name, phase=phase, circuit=circuit, unit=unit,
                           gain=gain, bias=bias, skew_us=skew, primary=primary, secondary=secondary,
                           side=side.upper(), raw_min=low, raw_max=high))
    for i in range(1, nd + 1):
        idx, name, phase, circuit, normal = row(5)
        require(int(idx) == i and normal in ("0", "1"), "invalid digital channel index or normal state")
        digital.append(dict(key=f"D{i}", name=name, phase=phase, circuit=circuit, normal=int(normal)))
    require(F(row(1)[0]) > 0, "invalid nominal line frequency")
    count = int(row(1)[0])
    require(count >= 0, "invalid rate count")
    rates, end = [], 0
    for _ in range(max(1, count)):
        rate, last = row(2)
        rate, last = F(rate), int(last)
        require(last > end and (rate > 0 if count else rate == 0), "invalid sample rate or end sample")
        if count:
            rates.append((rate, last))
        end = last
    start, trigger = stamp(row(2)), stamp(row(2))
    require(row(1)[0].upper() == "ASCII", "requires an ASCII DAT file")
    mult = F(row(1)[0])
    require(mult > 0, "time multiplier must be positive")
    require(next(rows, None) is None, "extra CFG fields after timemult")
    return Config(station, device, analog, digital, rates, end, start, trigger, mult)


@dataclass
class Sample:
    number: int
    tick: int | None
    nominal: Fraction | None
    raw: list
    states: list


def parse_dat(path, cfg):
    samples = []
    seg = 0
    t = F(0)
    width = 2 + len(cfg.analog) + len(cfg.digital)
    for n, row in enumerate(records(path), 1):
        require(len(row) == width, f"DAT sample {n}: expected {width} fields, got {len(row)}")
        require(int(row[0]) == n and n <= cfg.end, f"DAT expected consecutive sample {n} within CFG end")
        if cfg.rates and n > 1:
            if n > cfg.rates[seg][1]:
                seg += 1
            t += F(1000) / cfg.rates[seg][0]
        tick = int(row[1]) if row[1] else None
        raw = [int(value) for value in row[2:2+len(cfg.analog)]]
        states = row[2+len(cfg.analog):]
        require(all(bit in ("0", "1") for bit in states), f"DAT sample {n}: expected digital 0 or 1")
        samples.append(Sample(n, tick, t if cfg.rates else None, raw, list(map(int, states))))
    require(len(samples) == cfg.end, f"CFG declares {cfg.end} samples, DAT contains {len(samples)}")
    return samples


def timestamp_issue(samples):
    previous = None
    for s in samples:
        if s.tick is None:
            return f"missing DAT timestamp at sample {s.number}"
        if s.tick < 0:
            return f"negative elapsed timestamp at sample {s.number}; origin is ambiguous"
        if previous is not None and s.tick <= previous:
            return f"non-increasing DAT timestamps at samples {s.number-1},{s.number}"
        previous = s.tick
    return None


def analog_quality(raw, low, high):
    if raw == 99999:
        return "missing"
    if raw < low:
        return "below_min"
    if raw > high:
        return "above_max"
    return "ok"


def extract(cfg, samples, lo, hi, basis, dest):
    require(lo <= hi, "window start must be <= end")
    issue = timestamp_issue(samples)
    issues = {"recorded": issue, "nominal": None if cfg.rates else "CFG declares no sampling rate"}
    chosen = ("recorded" if not issue else "nominal") if basis == "auto" else basis
    require(issues[chosen] is None, f"unavailable {chosen} axis: {issues[chosen]}; axes: {issues}")
    offset = cfg.trigger_ms
    report = dict(format="trigger-folio/3", station=cfg.station, device=cfg.device,
                  start=cfg.start.isoformat(), trigger=cfg.trigger.isoformat(),
                  trigger_offset_ms=decimal(offset), timemult_us=decimal(cfg.mult),
                  rate_segments=[{"hz": decimal(r), "end_sample": n} for r, n in cfg.rates],
                  requested_basis=basis, chosen_basis=chosen, unavailable_reason=issues,
                  closed_window_ms=[str(lo), str(hi)], analog=cfg.analog, digital=cfg.digital,
                  predecessor=None, edges=[], selected_count=0, analog_exceptions=[])
    header = ["sample", "tick", "time_ms", "time_ms_exact", "recorded_ms", "nominal_ms",
              "recorded_minus_nominal_ms", *[c["key"] for c in cfg.analog + cfg.digital]]
    analog_parameters = []
    for ch in cfg.analog:
        key = ch["key"]
        header.extend([f"{key}_raw", f"{key}_quality"])
        analog_parameters.append((key, F(ch["gain"]), F(ch["bias"]), F(ch["raw_min"]), F(ch["raw_max"])))
    previous = None
    with (dest/"waveform.csv").open("w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(header)
        for s in samples:
            recorded = None if issue else s.tick * cfg.mult / 1000 - offset
            nominal = None if s.nominal is None else s.nominal - offset
            time = recorded if chosen == "recorded" else nominal
            if lo <= time <= hi:
                if not report["selected_count"] and previous:
                    prev_sample, prev_time = previous
                    report["predecessor"] = dict(sample=prev_sample.number, time_ms_exact=str(prev_time),
                                                 states=dict(zip([c["key"] for c in cfg.digital], prev_sample.states)))
                delta = None if recorded is None or nominal is None else recorded - nominal
                values, quality_fields = [], []
                for raw, (key, gain, bias, low, high) in zip(s.raw, analog_parameters):
                    quality = analog_quality(raw, low, high)
                    values.append("" if quality == "missing" else decimal(gain * raw + bias))
                    quality_fields.extend([raw, quality])
                    if quality != "ok":
                        report["analog_exceptions"].append(dict(sample=s.number, channel=key, raw=raw, quality=quality))
                writer.writerow([s.number, s.tick, decimal(time), str(time), decimal(recorded), decimal(nominal),
                                 decimal(delta), *values, *s.states, *quality_fields])
                if previous:
                    prev_sample, prev_time = previous
                    for channel, old, new in zip(cfg.digital, prev_sample.states, s.states):
                        if old != new:
                            report["edges"].append(dict(channel=channel["key"], name=channel["name"],
                                before=old, after=new, from_sample=prev_sample.number,
                                from_time_ms_exact=str(prev_time), sample=s.number, time_ms_exact=str(time)))
                report["selected_count"] += 1
            previous = s, time
    return report


def run(cfgpath, datpath, lo, hi, basis, output):
    cfg_bytes, dat_bytes = cfgpath.read_bytes(), datpath.read_bytes()
    cfg = parse_cfg(cfg_bytes)
    samples = parse_dat(dat_bytes, cfg)
    source_digests = {"cfg": digest(cfg_bytes), "dat": digest(dat_bytes)}
    del cfg_bytes, dat_bytes
    require(not output.exists(), f"output exists: {output} (choose a new directory)")
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(dir=output.parent, prefix=".folio-"))
    try:
        report = extract(cfg, samples, F(lo), F(hi), basis, stage)
        report["sha256"] = {**source_digests, "waveform.csv": digest((stage/"waveform.csv").read_bytes())}
        report["metadata_sha256"] = seal(report)
        (stage/"window.json").write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
        stage.rename(output)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cfg", type=Path)
    p.add_argument("dat", type=Path)
    p.add_argument("--start-ms", required=True, help="inclusive, relative to trigger; decimal or fraction")
    p.add_argument("--end-ms", required=True)
    p.add_argument("--basis", choices=("auto", "recorded", "nominal"), default="auto")
    p.add_argument("--out", required=True, type=Path, help="new directory for CSV and JSON")
    args = p.parse_args()
    try:
        r = run(args.cfg, args.dat, args.start_ms, args.end_ms, args.basis, args.out)
    except (OSError, ValueError, csv.Error, ZeroDivisionError) as e:
        p.exit(2, f"Trigger Folio: {e}\n")
    print(f"{r['chosen_basis']} | {r['selected_count']} samples | {len(r['edges'])} observed edges | {args.out}")
    for axis, issue in r["unavailable_reason"].items():
        if issue:
            print(f"{axis}: {issue}", file=sys.stderr)


if __name__ == "__main__":
    main()
