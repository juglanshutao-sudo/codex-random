"""Exercise the published CLI on a wire vector and common receiving errors."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

APP = Path(__file__).resolve().parents[1] / "packets.py"


def call(operation, *args, success=True):
    run = subprocess.run([sys.executable, "-B", APP, operation, *args],
                         capture_output=True, text=True)
    if success:
        assert run.returncode == 0, run.stderr
        return json.loads(run.stdout)
    assert run.returncode == 2 and run.stdout == "", run
    return {"exit": run.returncode, "stderr": run.stderr.strip()}


def main():
    with TemporaryDirectory() as directory:
        root = Path(directory)
        model = root / "model.json"
        other = root / "swapped.json"
        msg = root / "message.json"
        bare, bound, cut = [root / name for name in ("bare.pp", "bound.pp", "cut.pp")]
        model.write_text('{"bits":2,"alphabet":[["A",3],["B",1]]}')
        other.write_text('{"bits":2,"alphabet":[["B",3],["A",1]]}')
        msg.write_text(json.dumps(list("ABBAAAB")))
        call("encode", model, msg, bare)
        call("encode", "--bound", model, msg, bound)
        raw = bare.read_bytes()
        wire = bound.read_bytes()
        assert raw == bytes.fromhex("00000007b3")
        assert wire == bytes.fromhex("b1a763a44b2719058100000007b3")
        assert call("decode", "--bound", model, bound) == list("ABBAAAB")
        swapped = call("decode", other, bare)
        mismatch = call("decode", "--bound", other, bound, success=False)
        assert swapped == list("BAABBBA") and "model tag mismatch" in mismatch["stderr"]
        cuts = []
        for length in (0, 1, 8, 9, 12, 13):
            cut.write_bytes(wire[:length])
            rejected = call("decode", "--bound", model, cut, success=False)
            assert "truncated" in rejected["stderr"]
            cuts.append({"bytes_kept": length, **rejected})
        print(json.dumps({"source": "ABBAAAB", "manual_phrases": ["AB", "B", "AAA", "B"],
                          "bare_hex": raw.hex(), "bound_hex": wire.hex(),
                          "swapped_bare_decode": "".join(swapped), "swapped_bound": mismatch,
                          "truncations": cuts,
                          "bound_cost": call("replay", "--bound", model, bound)["tunstall"]}, indent=2))


if __name__ == "__main__":
    main()
