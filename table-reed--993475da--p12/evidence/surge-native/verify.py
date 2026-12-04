"""Compile the pinned Surge readers and check their dispatch using real Table Reed exports."""
import argparse
from array import array
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
from urllib.request import urlopen


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent
BANK = PROJECT / "examples" / "estuary-bank"
UPSTREAM = "https://raw.githubusercontent.com/surge-synthesizer/surge"
READER = "src/common/WAVFileSupport.cpp"
HEADER = "src/common/dsp/Wavetable.h"
VERSIONS = {
    "release_xt_1.3.4": (
        "f7b97c682ade0b87da85ca5968b63d5c7c98e68d",
        {READER: "4158c698bf789ddd42a03d5995fbbaba8bd4545313c96bb8ecc0d643b0fc4fa0",
         HEADER: "4c0f30bb4beb46e35da1b9f6b31b3c2f1e1708ba71fc7219a39e8c71980e46bb"},
    ),
    "Nightly": (
        "5bc43b6a4abaa4d132c71df3b7ea89b80777a14b",
        {READER: "845da7468922d218aedb2634bd308825e90cb91cf5e6c4b0346151ab2c7ad5bf",
         HEADER: "6dfc2347f699aab378c554c412ccd250a27962dfacb619bed9f4ed31a947ba75"},
    ),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compile_reader(name, cache, temp, compiler):
    commit, sources = VERSIONS[name]
    build = temp / name
    build.mkdir()
    for path, expected in sources.items():
        local = cache / commit / path
        if local.exists():
            contents = local.read_bytes()
        else:
            with urlopen(f"{UPSTREAM}/{commit}/{path}", timeout=30) as response:
                contents = response.read()
        require(sha(contents) == expected, f"Upstream hash mismatch for {commit}/{path}")
        if not local.exists():
            local.parent.mkdir(exist_ok=True, parents=True)
            local.write_bytes(contents)
        (build / Path(path).name).write_bytes(contents)
    # StringOps is unused in Wavetable.h. The storage shim supplies STL path conversion.
    (build / "StringOps.h").touch()
    (build / "filesystem").mkdir()
    (build / "filesystem" / "import.h").touch()
    binary = build / "capture"
    command = [compiler, "-std=c++17", "-O2", "-pthread", "-I", str(HERE), "-I", str(build)]
    if name == "Nightly":
        command.append("-DSURGE_NIGHTLY")
    subprocess.run(command + [str(build / "WAVFileSupport.cpp"), str(HERE / "capture.cpp"),
                              "-o", str(binary)], check=True)
    return binary


def chunks(path):
    data = path.read_bytes()
    require(data[:4] == b"RIFF" and data[8:12] == b"WAVE" and
            struct.unpack_from("<I", data, 4)[0] == len(data) - 8, f"{path.name}: RIFF size")
    result = {}
    offset = 12
    while offset < len(data):
        tag, length = struct.unpack_from("<4sI", data, offset)
        offset += 8
        require(tag not in result and offset + length <= len(data), f"{path.name}: chunk bounds")
        result[tag] = data[offset:offset + length]
        offset += length + length % 2
    require(offset == len(data), f"{path.name}: RIFF padding")
    return result


def normalized_pcm24(packed):
    raw = chunks(packed)
    require(struct.unpack_from("<HHIIHH", raw[b"fmt "]) == (1, 1, 48000, 144000, 3, 24),
            f"{packed.name}: expected mono 48 kHz PCM24")
    data = raw[b"data"]
    require(len(data) % 3 == 0, "Incomplete PCM24 sample")
    result = array("f", (int.from_bytes(data[i:i + 3], "little", signed=True) / (1 << 23)
                         for i in range(0, len(data), 3)))
    require(result.itemsize == 4, "A 32-bit C float is required")
    if sys.byteorder == "big":
        result.byteswap()
    return result.tobytes()


def write_chunks(dest, parts):
    body = bytearray(b"WAVE")
    for tag, payload in parts:
        body.extend(tag + struct.pack("<I", len(payload)) + payload)
        body.extend(bytes(len(payload) % 2))
    dest.write_bytes(b"RIFF" + struct.pack("<I", len(body)) + body)


def cli(*arguments):
    subprocess.run([sys.executable, str(PROJECT / "table_reed.py"), *map(str, arguments)],
                   stdout=subprocess.DEVNULL, check=True)


def make_cases(temp):
    packed = temp / "estuary-pcm24-cue.wav"
    shutil.copyfile(BANK / "packed.wav", packed)
    estuary = temp / "estuary-export.wav"
    cli("export-surge", BANK, estuary)
    expected = normalized_pcm24(packed)
    raw = chunks(estuary)
    require(raw[b"cue "] == chunks(packed)[b"cue "] and raw[b"srge"] == struct.pack("<II", 1, 1024),
            "Export must preserve Estuary cues and declare its period")
    require(raw[b"data"] == expected, "Estuary export differs from packed PCM")
    float_cue = temp / "estuary-float32-cue.wav"
    write_chunks(float_cue, ((tag, data) for tag, data in raw.items() if tag != b"srge"))
    unmarked = temp / "estuary-float32-unmarked.wav"
    write_chunks(unmarked, ((tag, data) for tag, data in raw.items() if tag not in (b"srge", b"cue ")))
    # Each successful case specifies independent expected geometry, mode and complete sample buffer.
    cases = [
        (packed, "24-bit PCM", None),
        (float_cue, "17 frames of 1024 samples", None),
        (estuary, None, (17, 1024, False, expected)),
        (unmarked, None, (17, 1024, True, expected)),
    ]
    for label, count, size in (("single", 1, 64), ("maximum", 256, 4096)):
        keys = [{"at": 0, "name": "First", "partials": [[1, 0.5, 0]]}]
        if count > 1:
            keys.append({"at": 1, "name": "Last", "partials": [[2, 0.625, 90]]})
        recipe = temp / f"{label}.json"
        recipe.write_text(json.dumps({"format": "table-reed/1", "name": label,
                                      "size": size, "keys": keys}))
        bank = temp / f"{label}-bank"
        cli("build", recipe, bank, "--frames", count)
        output = temp / f"{label}-export.wav"
        cli("export-surge", bank, output)
        samples = normalized_pcm24(bank / "packed.wav")
        frame_bytes = size * 4
        require(len(samples) == count * frame_bytes and
                len({samples[i:i + frame_bytes] for i in range(0, len(samples), frame_bytes)}) == count,
                f"{label} fixture needs {count} distinguishable frames")
        cases.append((output, None, (count, size, False, samples)))
        if count == 1:
            marked = temp / "single-with-cue-control.wav"
            parts = chunks(output)
            require(b"cue " not in parts, "A lone cue masks the single-frame srge period")
            parts[b"cue "] = chunks(bank / "packed.wav")[b"cue "]
            write_chunks(marked, parts.items())
            cases.append((marked, None, (4, 16, True, samples)))
    return cases


def check_case(binary, path, rejection, expected, temp):
    captured = temp / "captured.bin"
    run = subprocess.run([binary, path.name, captured], cwd=temp, capture_output=True, text=True,
                         check=True)
    result = json.loads(run.stdout)
    payload = captured.read_bytes()
    if rejection:
        require(result == {"returned": False, "build_calls": 0} and not payload and
                rejection in run.stderr, f"{path.name}: expected native rejection, got {run}")
        result["native_diagnostic"] = run.stderr.strip()
    else:
        count, size, sample, reference = expected
        require(result == {"returned": True, "build_calls": 1, "n_tables": count,
                           "n_samples": size, "flags": int(sample), "sample_mode": sample,
                           "append_silence": sample} and not run.stderr,
                f"{path.name}: unexpected native dispatch {run}")
        require(len(reference) == count * size * 4 and payload == reference,
                f"{path.name}: captured frames differ from normalized source PCM")
        result.update(exact_samples=count * size, build_input_sha256=sha(payload))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="directory for verified upstream source files")
    parser.add_argument("--output", type=Path, help="write JSON report here (default stdout)")
    args = parser.parse_args()
    compiler = os.environ.get("CXX", "c++")
    with tempfile.TemporaryDirectory(prefix="surge-reader-") as folder:
        temp = Path(folder)
        cases = make_cases(temp)
        report = {"compiler": subprocess.check_output([compiler, "--version"], text=True).splitlines()[0],
                  "input_sha256": {path.name: sha(path.read_bytes()) for path, _, _ in cases},
                  "readers": {}}
        for name, (commit, hashes) in VERSIONS.items():
            binary = compile_reader(name, args.cache or temp / "cache", temp, compiler)
            report["readers"][name] = {
                "commit": commit, "source_sha256": hashes,
                "observed": {path.name: check_case(binary, path, reason, expected, temp)
                             for path, reason, expected in cases},
            }
    text = json.dumps(report, indent=2) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
