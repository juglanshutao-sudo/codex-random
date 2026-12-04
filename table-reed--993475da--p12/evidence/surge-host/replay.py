"""Offline VST3 playback test of the shipped 17-frame Estuary bank (Linux)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import sys
import tempfile
import warnings

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[2]
BANK = ROOT / "examples" / "estuary-bank"
RATE = 48000
FRAMES, SIZE = 17, 1024
DEMO_FRAMES = (0, 6, 12, 16)
BUILDS = {
    "b8584398f314819241ca7287117d5559ed838d37ef08faab9847f27ba2993cec": "1.3.4",
    "c6629329231e3bce75d9b7441662a78e450c0ecc9a07434126177d5c44dc5b4c": "nightly 2026-11-29 5bc43b6",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pcm_chunk(wav):
    offset = 12
    while offset + 8 <= len(wav):
        tag, length = struct.unpack_from("<4sI", wav, offset)
        offset += 8
        if tag == b"data":
            return offset, length
        offset += length + length % 2
    raise ValueError("Missing WAVE data chunk")


def worker(plugin, mode, job):
    import pedalboard

    synth = pedalboard.load_plugin(str(plugin))
    if synth.name != "Surge XT":
        raise ValueError(f"Unexpected instrument {synth.name}")
    if mode == "old":
        return  # Only exercise the importer on the incompatible default bank.

    def set_text(name, value):
        p = synth._get_parameter("A Osc 1 " + name)
        p.raw_value = p.get_raw_value_for_text(value)

    set_text("Type", "Wavetable")
    synth.process([], .05, RATE, buffer_size=128, reset=False)
    for key, value in [("Solo", "On"), ("Retrigger", "On"), ("Skew Vertical", "0"),
                       ("Skew Horizontal", "0"), ("Saturate", "0"), ("Formant", "0")]:
        set_text(key, value)
    morph = synth._get_parameter("A Osc 1 Morph")
    if synth._get_parameter("A Osc 1 Type").string_value != "Wavetable" or not morph:
        raise RuntimeError("Surge did not expose the wavetable oscillator")
    profiles, audio, peaks = [], [], []
    for frame in range(FRAMES):
        morph.raw_value = frame / (FRAMES - 1)
        events = [([0x90, 69, 100], .02), ([0x80, 69, 0], .72)]
        stereo = synth.process(events, .8, RATE, buffer_size=128, reset=False)
        if stereo.shape != (2, 38400) or not np.isfinite(stereo).all():
            raise ValueError("Unexpected host audio buffer")
        peaks.append(float(np.max(abs(stereo))))
        # 0.4 s contains exactly 176 A4 cycles. Exclude note onset, release,
        # and the earlier Morph value. Phase and stereo gain don't affect ratios.
        steady = stereo[0, 12000:31200]
        fft = np.abs(np.fft.rfft(steady * np.hanning(len(steady))))
        partials = fft[np.arange(1, 25) * 176]
        if not partials[0] > 1:
            raise ValueError(f"Unmeasurable A4 fundamental at frame {frame}")
        profiles.append(partials / partials[0])
        if frame in DEMO_FRAMES and mode == "normal":
            audio.append(stereo[0])
    np.savez(job / "observations.npz", profiles=profiles, peaks=peaks)
    if audio:
        pcm = np.rint(np.concatenate(audio) * 32768).clip(-32768, 32767).astype("<i2")
        wavfile.write(job / "stops.wav", RATE, pcm)


def probe(plugin, mode, wav, temp):
    job = temp / mode
    library = job / "factory"
    fixture = library / "wavetables" / "Playback Test" / "Selected.wav"
    fixture.parent.mkdir(parents=True)
    fixture.write_bytes(wav)
    home = job / "user"
    (home / "Documents").mkdir(parents=True)
    # Run each fixture in a separate process. The real instrument enumerates
    # exactly one WAV in its factory wavetable directory and loads index zero.
    env = dict(os.environ, HOME=str(home), SURGE_DATA_HOME=str(library),
               XDG_CONFIG_HOME=str(home / ".config"), XDG_DATA_HOME=str(home / ".local/share"),
               XDG_CACHE_HOME=str(home / ".cache"), XDG_STATE_HOME=str(home / ".local/state"))
    cmd = [sys.executable, __file__, "--plugin", str(plugin), "--worker", mode, "--out", str(job)]
    res = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if res.returncode:
        raise RuntimeError(res.stdout)
    return job, res.stdout


def audit(observations, expected, source_profiles):
    profiles, peaks = observations["profiles"], observations["peaks"]
    # L-infinity distance across H1..H24, after division by the fundamental.
    distances = np.max(abs(profiles[:, None, :] - source_profiles[None, :, :]), axis=2)
    winners = distances.argmin(axis=1)
    errors = distances[np.arange(FRAMES), expected]
    if not np.array_equal(winners, expected) or np.max(errors) >= .015:
        raise RuntimeError(f"Unmatched source frames {winners.tolist()}, errors {errors.tolist()}")
    return {"nearest_source_frames": winners.tolist(), "max_ratio_error": float(errors.max()),
            "min_runner_up_distance": float(np.sort(distances, axis=1)[:, 1].min()),
            "per_stop_max_ratio_error": errors.round(8).tolist(),
            "render_peak_range": [float(peaks.min()), float(peaks.max())],
            "H2_H3_H8_over_H1_at_demo_stops": profiles[list(DEMO_FRAMES)][:, [1, 2, 7]].round(6).tolist()}


def replay(plugin, out, temp):
    import pedalboard

    wav = temp / "Estuary.wav"
    subprocess.run([sys.executable, str(ROOT / "table_reed.py"), "export-surge", str(BANK), str(wav)], check=True)
    raw = wav.read_bytes()
    start, length = pcm_chunk(raw)
    if length != FRAMES * SIZE * 4:
        raise ValueError("Unexpected output geometry")
    reversed_pcm = np.frombuffer(raw[start:start + length], "<f4").reshape(FRAMES, SIZE)[::-1]
    reverse = raw[:start] + reversed_pcm.tobytes() + raw[start + length:]
    # Independently measure the original PCM24 bank, not the float export.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", wavfile.WavFileWarning)
        rate, pcm = wavfile.read(BANK / "packed.wav")
    if rate != RATE or pcm.shape != (SIZE * FRAMES,):
        raise ValueError("Unexpected source bank")
    ref = abs(np.fft.rfft(pcm.astype(float).reshape(FRAMES, SIZE)))[:, 1:25]
    ref /= ref[:, 0, None]
    so = next((plugin / "Contents" / "x86_64-linux").glob("*.so"))
    binary_hash = digest(so)
    report = {
        "instrument": "Surge XT VST3", "build": BUILDS.get(binary_hash, "unlisted binary"),
        "plugin_binary_sha256": binary_hash, "host": f"Pedalboard {pedalboard.__version__}",
        "system": f"{platform.system()} {platform.machine()}", "python": platform.python_version(),
        "sample_rate": RATE, "buffer_size": 128, "note": "MIDI 69, velocity 100",
        "source_bank_packed_sha256": digest(BANK / "packed.wav"), "export_sha256": digest(wav),
        "reverse_control_sha256": hashlib.sha256(reverse).hexdigest(),
    }
    for mode, data, target in [("normal", raw, np.arange(FRAMES)),
                               ("reversed", reverse, np.arange(FRAMES)[::-1])]:
        job, log = probe(plugin, mode, data, temp)
        if "Wavetable Import Error" in log:
            raise RuntimeError(log)
        with np.load(job / "observations.npz") as obs:
            report[mode] = audit(obs, target, ref)
    _, old_log = probe(plugin, "old", (BANK / "packed.wav").read_bytes(), temp)
    lines = [line for line in old_log.splitlines() if "24-bit PCM" in line]
    if "Wavetable Import Error" not in old_log or not lines:
        raise RuntimeError(f"Legacy WAV error not observed: {old_log}")
    report["legacy_wav_plugin_diagnostic"] = lines[0]
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(temp / "normal" / "stops.wav"),
                    "-map_metadata", "-1", "-c:a", "flac", str(temp / "stops.flac")], check=True)
    report["audio"] = {"file": "stops.flac", "sha256": digest(temp / "stops.flac"),
                       "physical_frames": list(DEMO_FRAMES), "seconds_each": .8,
                       "format": "left VST3 output, 48 kHz mono, PCM16, fixed unity gain"}
    out.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(temp / "stops.flac", out / "stops.flac")
    (out / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{report['build']} passed. Results in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin", type=Path, required=True, help="Surge XT.vst3 bundle")
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    parser.add_argument("--worker", choices=["normal", "reversed", "old"], help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        worker(args.plugin, args.worker, args.out)
    else:
        if args.out.exists():
            parser.error("--out must be a new directory")
        with tempfile.TemporaryDirectory(prefix="surge-replay-") as scratch:
            replay(args.plugin.resolve(), args.out, Path(scratch))
