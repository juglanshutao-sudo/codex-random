#!/usr/bin/env python3
"""Compile and test static, linear mix-minus routing for remote callers."""
import argparse
import hashlib
import json
import math
import re
import struct
import sys
import tempfile
import wave
from contextlib import ExitStack
from collections import defaultdict, deque
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identifier(name):
    require(isinstance(name, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", name),
            f"invalid channel ID: {name!r}")
    return name


def roster(data):
    require(isinstance(data, dict) and isinstance(data.get("sources"), list), "expected sources list")
    roles = {}
    for row in data["sources"]:
        require(isinstance(row, dict), "source must be an object")
        name = identifier(row.get("id"))
        require(name not in roles, f"duplicate source: {name}")
        role = row.get("role")
        require(role in ("host", "remote", "program"), f"{name}: unknown role {role!r}")
        roles[name] = role
    require("host" in roles.values() and "remote" in roles.values(), "need a host and a remote")
    require(len(roles) <= 32, "maximum 32 input channels")
    return roles


def receivers(roles):
    return {f"to-{s}": s for s, role in roles.items() if role == "remote"}


def template(data):
    roles = roster(data)
    outputs = receivers(roles)
    require(not roles.keys() & outputs.keys(), "source collides with generated return ID")
    sends = [[s, out, "1"] for out, remote in outputs.items() for s in roles if s != remote]
    return {"sources": data["sources"], "buses": [], "sends": sends}


@dataclass
class Feed:
    gain: Fraction = Fraction(0)
    paths: int = 0
    examples: list = field(default_factory=list)


def compile_patch(data):
    roles = roster(data)
    outputs = receivers(roles)
    buses = data.get("buses")
    require(isinstance(buses, list), "expected buses list (can be empty)")
    names = list(roles) + [identifier(name) for name in buses] + list(outputs)
    require(len(names) == len(set(names)), "source, bus and return IDs must be unique")
    require(len(names) <= 256, "maximum 256 nodes")
    sends = data.get("sends")
    require(isinstance(sends, list) and len(sends) <= 2048, "expected up to 2048 sends")
    graph = defaultdict(list)
    indegree = dict.fromkeys(names, 0)
    for number, edge in enumerate(sends, 1):
        require(isinstance(edge, list) and len(edge) == 3, f"send {number}: expected [from,to,gain]")
        src, dest, raw = edge
        require(isinstance(src, str) and src in indegree and src not in outputs, f"send {number}: invalid origin {src}")
        require(isinstance(dest, str) and dest in indegree and dest not in roles, f"send {number}: invalid destination {dest}")
        require(type(raw) in (str, int, float) and len(str(raw)) <= 24
                and re.fullmatch(r"-?\d{1,8}(?:[./]\d{1,8})?", str(raw)),
                f"send {number}: expected signed integer, decimal or fraction (up to 8 digits per part)")
        try:
            gain = Fraction(str(raw))
        except ZeroDivisionError:
            raise ValueError(f"send {number}: gain denominator is zero") from None
        require(abs(gain) <= 16, f"send {number}: gain magnitude exceeds 16")
        if gain:
            graph[src].append((dest, gain, number))
            indegree[dest] += 1
    flow = {n: {} for n in names}
    for src in roles:
        flow[src][src] = Feed(Fraction(1), 1, [src])
    queue = deque(n for n in names if not indegree[n])
    visited = 0
    while queue:
        n = queue.popleft()
        visited += 1
        for dest, factor, number in graph[n]:
            for src, feed in flow[n].items():
                result = flow[dest].setdefault(src, Feed())
                result.gain += feed.gain * factor
                result.paths += feed.paths
                for path in feed.examples[:2-len(result.examples)]:
                    result.examples.append(f"{path} -[#{number} ×{factor}]-> {dest}")
            indegree[dest] -= 1
            if not indegree[dest]:
                queue.append(dest)
    require(visited == len(names), "active cycle: unresolved nodes " + ", ".join(n for n in names if indegree[n]))
    matrix, findings, bounds = {}, [], {}
    for dest, remote in outputs.items():
        matrix[dest] = {}
        for src in roles:
            feed = flow[dest].get(src, Feed())
            matrix[dest][src] = str(feed.gain)
            codes = []
            if src == remote and feed.paths:
                codes.append("SELF_RETURN")
            if src != remote and not feed.gain:
                codes.append("MISSING")
            if feed.paths > 1:
                codes.append("DUPLICATE")
            for code in codes:
                findings.append(dict(code=code, output=dest, source=src, net=str(feed.gain),
                                     paths=feed.paths, witnesses=feed.examples))
        bounds[dest] = str(sum(abs(Fraction(x)) for x in matrix[dest].values()))
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    return dict(format="return-bus/1", patch_sha256=hashlib.sha256(encoded).hexdigest(),
                inputs=list(roles), matrix=matrix, max_sum_abs=bounds,
                routing_ok=not findings, findings=findings)


def rounded_ratio(n, d):
    """Round exact PCM sample values, with half ties away from zero."""
    return (2*n+d)//(2*d) if n >= 0 else -((2*-n+d)//(2*d))


def weights(row):
    gains = [Fraction(value) for value in row.values()]
    d = math.lcm(*(gain.denominator for gain in gains))
    return d, [(i, int(gain*d)) for i, gain in enumerate(gains) if gain]


def read_patch(path):
    # Keep the fixed-point spelling available to the validator, even at 1e-8.
    return json.loads(path.read_text(encoding="utf-8"), parse_float=str)


def validate_riff(stream, frame_bytes):
    """wave rounds down partial frames. Check declared and physical bounds first."""
    stream.seek(0, 2)
    size = stream.tell()
    stream.seek(0)
    header = stream.read(12)
    require(len(header) == 12 and header[:4] == b"RIFF" and header[8:] == b"WAVE",
            "expected RIFF/WAVE")
    end = 8 + int.from_bytes(header[4:8], "little")
    require(end <= size, "truncated RIFF container")
    while stream.tell() + 8 <= end:
        tag, length = struct.unpack("<4sI", stream.read(8))
        offset = stream.tell()
        require(offset + length <= end, "chunk exceeds RIFF bounds")
        if tag == b"data":
            require(length % frame_bytes == 0, "data chunk ends in a partial PCM frame")
            return
        stream.seek(offset + length + (length % 2))
    raise ValueError("missing WAV data chunk")


def render(cert, source, target):
    require(cert["routing_ok"], "render refused: repair routing findings with audit")
    require(not target.exists() and not target.is_symlink(), f"output directory exists: {target}")
    require(target.parent.is_dir(), "parent directory must exist")
    with source.open("rb") as raw:
        validate_riff(raw, 2*len(cert["inputs"]))
        raw.seek(0)
        return render_stream(cert, raw, target)


def render_stream(cert, raw, target):
    with wave.open(raw, "rb") as inp:
        channels, width, rate, total, _, _ = inp.getparams()
        require(width == 2 and inp.getcomptype() == "NONE", "input must be 16-bit PCM WAV")
        require(channels == len(cert["inputs"]), f"expected {len(cert['inputs'])} channels, got {channels}")
        require(total > 0, "input WAV is empty")
        reader = struct.Struct("<" + "h" * channels)
        rows = [(name, *weights(row)) for name, row in cert["matrix"].items()]
        # Publish only after all frames, headers and the receipt are complete.
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            stage = Path(tmp, "returns")
            stage.mkdir()
            with ExitStack() as stack:
                writers, meters = {}, {}
                for name, _, _ in rows:
                    writer = stack.enter_context(wave.open(str(stage / (name + ".wav")), "wb"))
                    writer.setparams((1, 2, rate, 0, "NONE", "PCM"))
                    writers[name] = writer
                    meters[name] = dict(peak_before_clip=0, clipped_frames=0)
                count = 0
                while count < total:
                    n = min(4096, total-count)
                    chunk = inp.readframes(n)
                    require(len(chunk) == n*reader.size, "truncated input WAV")
                    frames = list(reader.iter_unpack(chunk))
                    for name, d, terms in rows:
                        samples = bytearray()
                        m = meters[name]
                        for frame in frames:
                            value = rounded_ratio(sum(frame[i]*k for i, k in terms), d)
                            m["peak_before_clip"] = max(m["peak_before_clip"], abs(value))
                            if value < -32768 or value > 32767:
                                m["clipped_frames"] += 1
                            samples.extend(struct.pack("<h", min(32767, max(-32768, value))))
                        writers[name].writeframesraw(samples)
                    count += n
            cert = dict(cert, sample_rate=rate, frames=total, levels=meters)
            (stage/"certificate.json").write_text(dump(cert), encoding="utf-8")
            require(not target.exists(), f"output directory exists: {target}")
            stage.rename(target)
    return cert


def dump(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name, desc in (("plan", "emit a direct mix-minus patch from a source roster"),
                       ("audit", "print a matrix certificate and any routing findings"),
                       ("render", "mix an interleaved PCM16 WAV into mono remote returns")):
        cmd = sub.add_parser(name, help=desc)
        cmd.add_argument("patch", type=Path)
        if name == "render":
            cmd.add_argument("input", type=Path)
            cmd.add_argument("output", type=Path, help="new directory")
    args = parser.parse_args(argv)
    try:
        data = read_patch(args.patch)
        if args.action == "plan":
            print(dump(template(data)), end="")
            return 0
        cert = compile_patch(data)
        if args.action == "render":
            cert = render(cert, args.input, args.output)
        print(dump(cert), end="")
        return 0 if cert["routing_ok"] else 2
    except (ValueError, TypeError, OSError, EOFError, wave.Error) as exc:
        print(f"return-bus: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
