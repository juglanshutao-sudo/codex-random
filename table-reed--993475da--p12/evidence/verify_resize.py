"""Reframe a 157-sample organ mixture into a 2048-sample oscillator slot."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def decode(path):
    raw = subprocess.check_output(["ffmpeg","-v","error","-i",path,"-f","f64le","-"])
    return np.frombuffer(raw,"<f8")


def verify(make_fixture):
    path = ROOT/"examples/organ-157.wav"
    n = 157
    if make_fixture:
        phase = 2*np.pi*np.arange(n)/n
        source = (.49*np.sin(phase)+.16*np.sin(2*phase+.43)+
                  .13*np.cos(5*phase-.12)+.075*np.sin(78*phase+.76))
        with path.open("xb") as f, wave.open(f,"wb") as wav:
            wav.setparams((1,2,44100,0,"NONE",""))
            wav.writeframes(np.rint(source*32768).astype("<i2").tobytes())
    source = decode(path)
    assert len(source) == n
    with TemporaryDirectory() as d:
        d=Path(d)
        recipe, bank = d/"organ.json", d/"bank"
        p = [sys.executable,"-B",ROOT/"table_reed.py"]
        importer = subprocess.check_output([*p,"import-wave",path,recipe,"--size","157",
                                            "--target-size","2048","--floor-db","-180"],text=True)
        subprocess.run([*p,"build",recipe,bank],capture_output=True,check=True)
        rebuilt = decode(bank/"packed.wav")
        assert len(rebuilt) == 2048
        # Closed-form odd-length periodic sinc interpolation, independent of the FFT importer.
        difference = np.arange(2048)[:,None]/2048 - np.arange(n)[None,:]/n
        weights = np.sinc(n*difference)/np.sinc(difference)
        expected = weights @ source
        maximum = float(np.max(abs(expected-rebuilt)))
        report = {"source_samples":n,"target_samples":len(rebuilt),
                  "import":importer.strip().split(" | ",1)[1],
                  "peak_error_vs_periodic_sinc_fs":maximum,
                  "peak_error_pcm24_lsb":maximum*2**23}
        print(json.dumps(report,indent=2))
        assert maximum*2**23 <= .501


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--make-fixture",action="store_true")
    verify(parser.parse_args().make_fixture)
