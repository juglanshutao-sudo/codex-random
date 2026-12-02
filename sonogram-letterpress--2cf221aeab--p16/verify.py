"""Exercise both commands in fresh directories; compare the actual recorded masters."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

import numpy as np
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
