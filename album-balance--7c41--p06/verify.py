"""Repeat the CLI workflow and independently audit PCM gain, timing and loudness."""
import argparse
import ctypes
import ctypes.util
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import wave

from demo import score

APP = Path(__file__).with_name("album.py").resolve()


def run(*args, ok=True, binary=False):
    proc = subprocess.run(list(map(str, args)), capture_output=True, text=not binary)
    if (proc.returncode == 0) != ok:
        raise AssertionError((args, proc.returncode, proc.stderr))
    return proc


def album(paths, destination, *flags, ok=True):
    run(sys.executable, APP, *paths, "-o", destination, *flags, ok=ok)
    if ok:
        return json.loads((destination / "report.json").read_text())
    assert not destination.exists()


def reference_lufs(paths, rate, channels):
    """Streaming BS.1770 reference through the independent libebur128 library."""
    lib = ctypes.CDLL(ctypes.util.find_library("ebur128") or "libebur128.so.1")
    ptr = ctypes.c_void_p
    lib.ebur128_init.argtypes = [ctypes.c_uint, ctypes.c_ulong, ctypes.c_int]
    lib.ebur128_init.restype = ptr
    lib.ebur128_add_frames_double.argtypes = [ptr, ptr, ctypes.c_size_t]
    lib.ebur128_loudness_global.argtypes = [ptr, ctypes.POINTER(ctypes.c_double)]
    lib.ebur128_destroy.argtypes = [ctypes.POINTER(ptr)]
    meter = ptr(lib.ebur128_init(channels, rate, 5))  # EBUR128_MODE_I
    assert meter
    try:
        for path in paths:
            data = run("ffmpeg","-v","error","-i",path,"-f","f64le","-",binary=True).stdout
            assert lib.ebur128_add_frames_double(meter, data, len(data)//(channels*8)) == 0
        value = ctypes.c_double()
        assert lib.ebur128_loudness_global(meter, ctypes.byref(value)) == 0
        return value.value
    finally:
        lib.ebur128_destroy(ctypes.byref(meter))


def validate(real):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        score(root / "suite")
        tracks = sorted((root / "suite").glob("*.wav"))
        out = root / "release"
        report = album(tracks, out)
        assert report["status"] == "target_met"
        common = 10 ** (report["shared_gain_db"] / 20)
        error = 0
        for source, item in zip(tracks, report["tracks"]):
            path = out / item["file"]
            assert hashlib.sha256(path.read_bytes()).hexdigest() == item["wav_sha256"]
            rec = run("ffmpeg", "-v", "error", "-i", path, "-f", "f64le", "-",
                      binary=True).stdout
            with wave.open(str(source)) as f:
                raw = f.readframes(f.getnframes())
            assert len(rec) == 4 * len(raw)
            delta = max(abs(dst[0] - src[0] / 32768 * common) for src, dst in
                        zip(struct.iter_unpack("<h", raw), struct.iter_unpack("<d", rec)))
            error = max(error, delta)
        assert error < 2e-7
        integrated = reference_lufs([out/"001.wav", out/"002.wav"],44100,2)
        assert abs(integrated - report["after"]["lufs"]) < .15
        print(f"PASS suite: {integrated:.4f} LUFS independent meter, max PCM error {error:.3g}")
        peak = album(tracks, root/"limited", "--target", -5, "--ceiling", -8)
        assert peak["status"] == "peak_limited" and peak["worst_output_dbtp"] <= -8
        print(f"PASS peak-limited: {peak['after']['lufs']} LUFS, {peak['worst_output_dbtp']} dBTP")
        silent = root/"silent.wav"
        with wave.open(str(silent), "wb") as f:
            f.setparams((2, 2, 44100, 0, "NONE", ""))
            f.writeframes(bytes(44100*4))
        album([silent], root/"rejected", ok=False)
        malformed = root/"truncated.flac"
        malformed.write_bytes(b"fLaC\x00")
        album([tracks[0], malformed], root/"partial", ok=False)
        hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()}
        run(sys.executable, APP, *tracks, "-o", out, ok=False)
        assert hashes == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()}
        assert not list(root.glob(".*.album-balance.lock"))
        print("PASS silence, malformed second source, existing destination preservation")
        if real:
            source = Path("/usr/share/sounds/freedesktop/stereo")
            converted = []
            for name in ("alarm-clock-elapsed", "phone-incoming-call"):
                dest = root/(name + ".flac")
                run("ffmpeg", "-v", "error", "-i", source/(name+".oga"), "-ar", "48000",
                    "-ac", "2", "-c:a", "flac", dest)
                converted.append(dest)
            measured = album(converted, root/"real")
            assert len(measured["tracks"]) == 2
            print("PASS freedesktop two-track album",
                  json.dumps({k: measured[k] for k in ("before","after","status","shared_gain_db")}))
            print("Real source PCM fingerprints:",
                  [t["decoded_f64le_sha256"] for t in measured["tracks"]])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--real", action="store_true", help="also test Debian freedesktop sound theme")
    validate(p.parse_args().real)
