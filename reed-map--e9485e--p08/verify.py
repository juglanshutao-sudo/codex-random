"""Offline end-to-end checks of editable projects, SFZ coverage and audio."""
import csv
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import wave

ROOT = Path(__file__).resolve().parent
CLI = ROOT / "reedmap.py"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(*args, code=0):
    p = subprocess.run([sys.executable, "-B", str(CLI), *map(str, args)],
                       text=True, capture_output=True)
    require(p.returncode == code, f"{args}: exit={p.returncode}: {p.stderr} {p.stdout}")
    return p.stdout


def data(path):
    with wave.open(str(path)) as f:
        return f.getparams()[:4], f.readframes(f.getnframes())


def check_bundle(directory):
    # Read back the independent SFZ text rather than reusing the project matcher.
    text = (directory / "instrument.sfz").read_text()
    zones = [dict(item.split("=", 1) for item in block.split()) for block in text.split("<region>")[1:]]
    require(len(zones) == 4, "expected four SFZ regions")
    rows = list(csv.DictReader((directory/"keyboard.csv").read_text().splitlines()))
    for key in range(128):
        for velocity in range(1, 128):
            def hits(table):
                return [r for r in table if int(r["lokey"]) <= key <= int(r["hikey"])
                        and int(r["lovel"]) <= velocity <= int(r["hivel"])]
            matches = hits(zones)
            expected = int(69 <= key <= 83)
            require(len(matches) == len(hits(rows)) == expected, f"coverage at {key},{velocity}")
            if expected:
                r = matches[0]
                note, root = ("C4",72) if key <= 75 else ("G4",79)
                layer = "Soft" if velocity <= 70 else "Normal"
                origin = ROOT/"example/samples"/f"{layer}-{note}.wav"
                require((directory/r["sample"]).read_bytes() == origin.read_bytes(), "selected sample")
                require(int(r["pitch_keycenter"]) == root and hits(rows)[0]["sample"] == r["sample"],
                        "root or keyboard table differs")
    print("All 16,256 playable MIDI key/velocity combinations checked against SFZ. 1,905 in instrument range.")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        example = work/"source"
        shutil.copytree(ROOT/"example/samples", example/"samples")
        shutil.copy(ROOT/"example/reeds.json", example/"map.json")
        p = example/"map.json"
        require(json.loads(run("audit", p))["valid"], "valid map")
        dest = work/"Portable 包"
        run("export", p, dest)
        check_bundle(dest)
        q = dest/"instrument.json"
        require(json.loads(run("audit", q))["valid"], "relocated map")
        require(json.loads(run("compare", p, q))["changed"] == 0, "portable aliases changed sound")
        revised = json.loads(q.read_text())
        revised["regions"][0]["root"] += 1
        edited = dest/"edited.json"
        edited.write_text(json.dumps(revised))
        difference = json.loads(run("compare", q, edited))
        region = revised["regions"][0]
        count = ((region["keys"][1]-region["keys"][0]+1)
                 * (region["velocities"][1]-region["velocities"][0]+1))
        require(difference["changed"] == count and len(difference["rectangles"]) == 1, "changed bindings")
        rectangle = difference["rectangles"][0]
        require(rectangle["keys"] == region["keys"] and rectangle["velocities"] == region["velocities"]
                and rectangle["after"]["root"]-rectangle["before"]["root"] == 1, "root diff rectangle")
        for f in (ROOT/"example/instrument").rglob("*"):
            if f.is_file():
                require((dest/f.relative_to(ROOT/"example/instrument")).read_bytes() == f.read_bytes(),
                        f"checked-in package drift {f}")
        shutil.move(example, work/"hidden")
        require(json.loads(run("probe", q, 75, 70))["region"] == "soft-c", "source dependency")
        run("preview", q, 72, 71, work/"root.wav")
        require(data(work/"root.wav") == data(ROOT/"example/samples/Normal-C4.wav"), "native PCM mismatch")
        selected = json.loads(run("preview", q, 74, 71, work/"up.wav"))
        require(selected["frames"] == 21382 and data(work/"up.wav") == data(ROOT/"evidence/D5-normal.wav"),
                "transposed PCM mismatch")
        run("preview", q, 74, 71, work/"up.wav", code=2)
        run("probe", q, 74, 0, code=2)
        # RIFF pads odd chunks, while multibyte stereo PCM must end on a whole frame.
        def wave_fixture(name, channels, width, frames):
            target = work/name
            with wave.open(str(target), "wb") as f:
                f.setparams((channels, width, 24000, 0, "NONE", "not compressed"))
                f.writeframes(frames)
            return target
        malformed = wave_fixture("fragment.wav", 2, 2, bytes(8))
        buf = bytearray(malformed.read_bytes())
        struct.pack_into("<I", buf, 40, 7)
        malformed.write_bytes(buf)
        odd = wave_fixture("odd.wav", 1, 1, bytes([0, 128, 255]))
        odd_bytes = bytearray(odd.read_bytes())
        odd_bytes.append(0)
        struct.pack_into("<I", odd_bytes, 4, len(odd_bytes)-8)
        odd.write_bytes(odd_bytes)
        frame_map = work/"frame-map.json"
        run("init", frame_map, "--name", "frame audit", "--keys", 60, 60)
        region = ("--keys", 60, 60, "--root", 60, "--velocities", 1, 127)
        run("put", frame_map, "x", malformed, *region, code=2)
        run("put", frame_map, "x", odd, *region)
        require(json.loads(run("probe", frame_map, 60, 70))["frames"] == 3, "RIFF padding")
        # Start a fresh project. The awkward source filename is legal on supported hosts.
        sample = work/"reed take=soft.wav"
        params, raw = data(ROOT/"example/samples/Soft-C4.wav")
        with wave.open(str(sample), "wb") as f:
            f.setparams((2, 3, 24000, 0, "NONE", "not compressed"))
            for_left_right = b"".join((n * 256).to_bytes(3, "little", signed=True) +
                                      (-n * 128).to_bytes(3, "little", signed=True)
                                      for n in struct.unpack("<24000h", raw))
            f.writeframes(for_left_right)
        p = work/"custom.json"
        run("init", p, "--name", "two bindings", "--keys", 0, 1)
        def put(rid, low, high, root=0):
            return ("put", p, rid, sample, "--keys", 0, 1, "--velocities", low, high, "--root", root)
        run(*put("p", 1, 64))
        partial = json.loads(run("audit", p, code=2))
        require(partial["counts"]["gap"] == 126, "partial range")
        run(*put("f", 64, 127))
        broken = json.loads(run("audit", p, code=2))
        require(broken["counts"]["overlap"] == 2 and broken["defects"][0]["velocities"] == [64,64],
                "overlap endpoints")
        run("probe", p, 1, 64, code=2)
        run("export", p, work/"bad", code=2)
        require(not (work/"bad").exists(), "partially exported")
        before = p.read_bytes()
        run(*put("f", 65, 127, 128), code=2)
        require(before == p.read_bytes(), "bad edits changed mapping")
        run(*put("f", 65, 127))
        bundle = work/"fixed"
        run("export", p, bundle)
        require(len(list((bundle/"samples").glob("*.wav"))) == 1, "shared sample duplication")
        run("preview", p, 0, 127, work/"24bit.wav")
        par, stereo = data(work/"24bit.wav")
        require(par[:3] == (2,2,24000) and stereo[:400:4] == raw[:200:2], "24-bit stereo conversion")
        run("remove", p, "f")
        require(json.loads(run("audit", p, code=2))["counts"]["gap"] == 126, "removed region")
        sample.write_bytes(sample.read_bytes()[:-12])
        require("truncated" in str(json.loads(run("audit", p, code=2))["sample_errors"]), "truncated sample")
        sample.unlink()
        require(bool(json.loads(run("audit", p, code=2))["sample_errors"]), "missing sample")
        print("Portable bundle, byte-identical root, +2 pitch preview, stereo 24-bit, edit/repair,")
        print("truncated/missing audio, note-on 0 rejection and existing-destination checks passed.")


if __name__ == "__main__":
    main()
