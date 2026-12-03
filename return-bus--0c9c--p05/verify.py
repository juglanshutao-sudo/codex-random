"""Replay author acceptance, including fractional gains, corrupt WAVs, and switched ports."""
import json
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def call(args, code=0):
    p = subprocess.run([sys.executable, "-B", *map(str,args)], cwd=ROOT,
                       capture_output=True, text=True)
    if p.returncode != code:
        raise RuntimeError(f"{args}: wanted {code}, got {p.returncode}; {p.stderr}")
    return p.stdout


def main():
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        show = "examples/show.json"
        plan = json.loads(call(["return_bus.py", "plan", show]))
        plan["sends"][0][2] = "TINY"
        patch = d/"decimal.json"
        patch.write_text(json.dumps(plan).replace('"TINY"', "0.00000001"))
        cert = json.loads(call(["return_bus.py", "audit", patch]))
        assert cert["matrix"]["to-london"]["studio"] == "1/100000000"
        patch.write_text(patch.read_text().replace("0.00000001", '"0.00000001"'))
        assert json.loads(call(["return_bus.py", "audit", patch]))["patch_sha256"] == cert["patch_sha256"]

        faults = json.loads(call(["return_bus.py","audit","examples/wrong-aux.json"],2))
        assert {x["code"] for x in faults["findings"]} == {"DUPLICATE","SELF_RETURN","MISSING"}
        wav, out = d/"in.wav", d/"out"
        call(["examples/linecheck.py", wav])
        call(["return_bus.py", "render", show, wav, out])
        print(call(["examples/check_audio.py", wav, out]), end="")
        for dest in ("to-london.wav", "to-accra.wav"):
            assert (out/dest).read_bytes() == (ROOT/"evidence"/dest).read_bytes()

        broken = bytearray(wav.read_bytes())
        pos = broken.index(b"data")+4
        size, = struct.unpack_from("<I", broken, pos)
        struct.pack_into("<I", broken, pos, size-1)
        wav.write_bytes(broken)
        call(["return_bus.py", "render", show, wav, d/"bad"], 1)
        assert not (d/"bad").exists()

        call(["calibration.py","make",show,d/"pilot.wav"])
        call(["return_bus.py","render",show,d/"pilot.wav",d/"ref"])
        good = json.loads(call(["calibration.py","measure",show,d/"ref","--tolerance","0"]))
        assert good["measured_ok"]
        (d/"swap").mkdir()
        for a,b in [("accra","london"),("london","accra")]:
            shutil.copy(d/"ref"/f"to-{a}.wav", d/"swap"/f"to-{b}.wav")
        bad = json.loads(call(["calibration.py","measure",show,d/"swap"], 2))
        assert sorted(bad["failures"]) == [[r,s] for r in ("to-accra","to-london") for s in ("accra","london")]
        print("Fractional gain, patch digest, routing faults, partial-frame rejection, eight calibration cells and four swapped cells matched.")


if __name__ == "__main__":
    main()
