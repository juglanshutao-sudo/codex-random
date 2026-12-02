"""Bake the same recipe on two grids and measure the decoded audition against the score."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import table_reed as tr


def cli(*args):
    return subprocess.check_output([sys.executable, "-B", ROOT/"table_reed.py", *map(str,args)],text=True).strip()


def decode(p):
    b = subprocess.check_output(["ffmpeg","-v","error","-i",p,"-f","f64le","-"])
    return np.frombuffer(b,"<f8")


def run(output):
    src = ROOT/"examples/key-stop.json"
    keys = json.loads(src.read_text())["keys"]
    rate = 24000
    n = rate*2
    t = np.arange(n)/rate
    pos = np.arange(n)/(n-1)
    truth = np.zeros(n)
    for harmonic in sorted({h for k in keys for h,_,_ in k["partials"]}):
        angles = []
        for key in keys:
            partials = {h:a*np.exp(1j*np.deg2rad(phase)) for h,a,phase in key["partials"]}
            angles.append(partials.get(harmonic,0j))
        amp = np.interp(pos,[k["at"] for k in keys],angles)
        truth += np.imag(amp*np.exp(2j*np.pi*harmonic*196*t))
    clips = []
    result = {}
    with TemporaryDirectory() as directory:
        for name,option in [("fixed_five",["--frames","5"]),("adaptive",[])]:
            bank = Path(directory)/name
            message = cli("build",src,bank,*option)
            path = bank.with_suffix(".wav")
            cli("scan",bank,path,"--hz",196,"--seconds",2,"--rate",rate)
            samples = decode(path)
            # The default 8 ms attack/release is excluded from the analytic comparison.
            rms = float(np.sqrt(np.mean((truth[240:-240]-samples[240:-240])**2)))
            info = json.loads((bank/"manifest.json").read_text())
            result[name] = {"build":message.split(" | ",1)[1], "frames":info["count"],
                            "max_cycle_rms_error":info["fit"]["max_rms"],
                            "scan_rms_error_vs_score_fs":rms}
            clips.append(samples)
        assert result["fixed_five"]["scan_rms_error_vs_score_fs"] > .06
        assert result["adaptive"]["scan_rms_error_vs_score_fs"] < 2e-7
        comparison = np.concatenate([clips[0],np.zeros(rate//4),clips[1]])
        if output:
            tr.fresh_file(output,lambda p: tr.write_wav(p,comparison,rate))
        else:
            shipped = decode(ROOT/"examples/key-stop-comparison.wav")
            assert np.array_equal(shipped,comparison)
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write-comparison",type=Path)
    run(p.parse_args().write_comparison)
