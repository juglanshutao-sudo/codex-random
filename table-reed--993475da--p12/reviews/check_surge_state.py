"""Repeat the independent Estuary VST3 render and saved-patch inspection.

Usage: python check_surge_state.py PLUGIN.vst3 EXPORTED.wav ESTUARY_BANK NEW_WORKDIR
Requires Linux x86-64, numpy and pedalboard 0.9.26.
"""
import hashlib
import os
from pathlib import Path
import shutil
import struct
import sys
import wave
import xml.etree.ElementTree as ET

import numpy as np
import pedalboard


def reference_frames(bank):
    frames = []
    for path in sorted((bank / "frames").glob("*.wav")):
        with wave.open(str(path)) as wav:
            assert (wav.getnframes(), wav.getsampwidth(), wav.getnchannels()) == (1024, 3, 1)
            data = wav.readframes(1024)
        frames.append([int.from_bytes(data[i:i + 3], "little", signed=True) / 8388608
                       for i in range(0, len(data), 3)])
    reference = np.asarray(frames, dtype=np.float32)
    assert reference.shape == (17, 1024)
    return reference


def component_bytes(raw_state):
    assert raw_state[:4] == b"VC2!"
    xml = ET.fromstring(raw_state[8:].rstrip(b"\0"))
    length, encoded = xml.findtext("IComponent").split(".", 1)
    alphabet = ".ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+"
    data = bytearray()
    value = bits = 0
    for character in encoded:
        value |= alphabet.index(character) << bits
        bits += 6
        if bits >= 8:
            data.append(value & 255)
            bits -= 8
            value >>= 8
    assert len(data) == int(length)
    return data


def main(plugin, table, bank, work):
    work.mkdir(parents=True)
    resource = work / "factory" / "wavetables" / "Review"
    resource.mkdir(parents=True)
    shutil.copyfile(table, resource / "FDeepProof.wav")
    os.environ["SURGE_DATA_HOME"] = str(work / "factory")
    config = work / "config"
    documents = work / "documents"
    config.mkdir()
    documents.mkdir()
    (config / "user-dirs.dirs").write_text(f'XDG_DOCUMENTS_DIR="{documents}"\n')
    os.environ["XDG_CONFIG_HOME"] = str(config)
    synth = pedalboard.load_plugin(str(plugin))

    def setting(name, value):
        parameter = synth._get_parameter(f"A Osc 1 {name}")
        parameter.raw_value = parameter.get_raw_value_for_text(value)

    setting("Type", "Wavetable")
    synth.process([], .075, 48000, buffer_size=64, reset=False)
    for name, value in [("Solo", "On"), ("Retrigger", "On"), ("Skew Vertical", "0"),
                        ("Skew Horizontal", "0"), ("Formant", "0"), ("Saturate", "0")]:
        setting(name, value)
    morph = synth._get_parameter("A Osc 1 Morph")
    frames = reference_frames(bank)
    harmonics = np.arange(1, 25)
    signatures = np.abs(np.fft.rfft(frames, axis=1))[:, harmonics]
    signatures /= signatures[:, :1]
    order = [*range(0, 17, 2), *range(15, 0, -2)]
    errors = []
    peaks = []
    for index in order:
        morph.raw_value = index / 16
        audio = synth.process([([0x90, 69, 93], .025), ([0x80, 69, 0], .46)],
                              .55, 48000, buffer_size=64, reset=False)
        assert audio.shape == (2, 26400)
        peaks.append(float(np.max(np.abs(audio))))
        signal = audio[0, 7800:17400] * np.hanning(9600)
        magnitudes = np.abs(np.fft.rfft(signal))[88 * harmonics]
        distances = np.sqrt(np.mean((signatures - magnitudes / magnitudes[0]) ** 2, axis=1))
        assert np.count_nonzero(distances <= distances[index]) == 1
        errors.append(float(distances[index]))

    state = component_bytes(synth.raw_state)
    tag, xml_length, *wavetable_sizes = struct.unpack_from("<4s7I", state)
    assert tag == b"sub3" and wavetable_sizes == [12 + frames.size * 2, 0, 0, 0, 0, 0]
    offset = 32 + xml_length
    header = struct.unpack_from("<4sIHH", state, offset)
    assert header == (b"\0" * 4, 1024, 17, 4)
    saved = np.frombuffer(state, "<i2", offset=offset + 12, count=frames.size)
    np.testing.assert_array_equal(saved, np.trunc(frames.ravel() * 16384).astype("<i2"))
    print("Requested and recovered frames", order)
    print("Maximum 24-partial RMS ratio error", max(errors), "peak range", min(peaks), max(peaks))
    print("Saved patch size, frames, flags", header[1:], "matching samples", saved.size)
    print("Saved int16 sample SHA-256", hashlib.sha256(saved.tobytes()).hexdigest())


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
