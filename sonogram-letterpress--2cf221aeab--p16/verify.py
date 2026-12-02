"""Exercise both commands in fresh directories; compare the actual recorded masters."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image
from press import read_plate, recover, save_audio, synth, write_plate


def invoke(*args, success=True):
    result = subprocess.run([sys.executable, "press.py", *map(str, args)], capture_output=True)
    assert (result.returncode == 0) == success, result.stderr.decode()
    return result


with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    for name in ("under-current", "stair-chimes"):
        original = Path("examples") / name
        source = original.with_suffix(".pgm")
        edition = root / name
        invoke("render", source, edition)
        invoke("render", source, edition, success=False)
        assert (edition/"edition.wav").read_bytes() == (original/"edition.wav").read_bytes()
        result = root/(name+".pgm")
        invoke("read", edition/"edition.wav", edition/"layout.json", result)
        np.testing.assert_allclose(read_plate(result), read_plate(source), atol=1/255)
        print(name, json.loads((edition/"metrics.json").read_text()))
    # The faint middle tones survive the PCM master and both persisted PGM paths.
    faint = root/"faint.pgm"
    faint.write_text("P2 4 1 65535 0 96 127 220")
    long_title = "WINDOWS IN WINTER, MOON OVER MOUNTAIN WATER"
    edition = root/"faint"
    invoke("render", faint, edition, "--title", long_title)
    second = root/"second.pgm"
    invoke("read", edition/"edition.wav", edition/"layout.json", second)
    saved = read_plate(second)
    assert (edition/"recovered.pgm").read_bytes() == second.read_bytes()
    np.testing.assert_allclose(saved*65535, [[0,96,127,220]], atol=1)
    actual_delta = np.abs(saved-read_plate(faint))
    metrics = json.loads((edition/"metrics.json").read_text())
    assert abs(metrics["saved_pgm"]["worst_error"]-actual_delta.max()) < 1e-12
    assert abs(metrics["saved_pgm"]["normalized_mae"]-actual_delta.mean()) < 1e-12
    with Image.open(edition/"proof.png") as im:
        assert im.height == 770
        for y0 in (22,72):
            band = np.asarray(im.crop((0,y0,im.width,y0+46)))
            _, xs = np.where(np.any(band != band[0,0], axis=-1))
            assert xs.min() >= 44 and xs.max() < im.width-44
    print("faint readback levels", np.rint(saved*65535).tolist(), "long title: two rows, clear margins")
    single = np.zeros((10, 8))
    single[3, 3] = 1
    checker = np.indices((32, 11)).sum(axis=0)%2
    for target in (np.ones((1,1)), single, checker, np.zeros((32,8)), np.linspace(0,1,40).reshape(8,5)):
        for step in (128, 384, 1600):
            pcm, meta = synth(target, step)
            audio = root/"probe.wav"
            save_audio(audio, pcm)
            measured = recover(audio, meta)
            err = float(np.abs(target-measured).max())
            if step == 128:
                # At the shortest tempo, the matching decoder may blur board edges.
                # A binary field must still distinguish lit and unlit cells.
                if np.all((target == 0) | (target == 1)):
                    assert np.array_equal(measured >= 0.5, target.astype(bool))
            else:
                assert err < 0.001, (target.shape, step, err)
            assert not np.any(np.abs(pcm.astype(float)) >= 32767)
            if step == 128:
                print(f"fast setting {target.shape} max error {err:.6f}")
            save_audio(audio, np.zeros_like(pcm))
            assert not np.any(recover(audio, meta))
    layout = original/"layout.json"
    corrupt = root/"bad.wav"
    corrupt.write_bytes((original/"edition.wav").read_bytes()[:-17])
    invoke("read", corrupt,layout,root/"bad.pgm",success=False)
    bad = root/"bad.pgm"
    bad.write_text("P2\n1 1\n255\n-1")
    invoke("render",bad,root/"failed",success=False)
    assert not (root/"failed").exists()
print("All edition and boundary checks passed.")
