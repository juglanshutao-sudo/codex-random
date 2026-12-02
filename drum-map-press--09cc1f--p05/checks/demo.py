"""Reproduce the full success, failure and recovery path with a fresh output dir."""
import argparse
from pathlib import Path
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import wave

ROOT = Path(__file__).resolve().parents[1]


def demo(out, java=False, audio=False):
    out.mkdir(parents=True, exist_ok=False)
    log = []

    def invoke(argv, expected=0):
        args = list(map(str, argv))
        proc = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
        shown = [arg.replace(str(out) + "/", "OUT/") for arg in args]
        cmd = shlex.join(shown)
        if proc.returncode != expected:
            raise RuntimeError(f"{cmd}: expected {expected}, got {proc.returncode}\n{proc.stderr}")
        log.extend([f"$ {cmd}", f"exit {proc.returncode}"])
        if proc.stderr:
            log.append(proc.stderr.strip())
        return proc.stdout.strip()

    p = ["python3", "-B"]
    base = p + ["drum_map.py"]
    log.append(invoke(base + ["inspect", "samples/adjacent.mid"]))
    for label, source, keymap, rc in [
        ("adjacent", "adjacent", "merged", 0), ("overlap", "overlap", "merged", 2),
        ("retrigger", "retrigger", "merged", 2), ("recovered", "overlap", "separate", 0),
    ]:
        src, csv = f"samples/{source}.mid", f"samples/{keymap}.csv"
        output, report = out/f"{label}.mid", out/f"{label}.json"
        result = json.loads(invoke(base + ["convert", src, "--track", 2, "--channel", 10,
                                 "--map", csv, "--output", output, "--report", report], rc))
        assert output.is_file() == (rc == 0)
        assert json.loads(report.read_text()) == result
        log.append(f"{label}: {result['status']}, {sum(r['pairs'] for r in result['keys'])} pairs; "
                   f"issues={[(r['kind'],r['tick'],r['position']) for r in result['issues']]}")
        if rc == 0 and java:
            log.append(invoke(["java", "checks/Readback.java", src, output, csv]))
    if audio:
        sound = out/"recovered.ogg"
        invoke(p + ["checks/render.py", out/"recovered.mid", sound])
        with tempfile.TemporaryDirectory() as tmp:
            pcm = Path(tmp)/"out.wav"
            invoke(["ffmpeg","-loglevel","error","-i",sound,"-ac","1","-ar","8000",pcm])
            with wave.open(str(pcm)) as w:
                import array
                samples = array.array("h", w.readframes(w.getnframes()))
                if sys.byteorder != "little":
                    samples.byteswap()
                peak = max(map(abs,samples))
                assert len(samples) >= 24000 and peak > 1000
                log.append(f"Decoded GM recording: 8 kHz mono check, {len(samples)} frames, peak {peak}/32768.")
        if shutil.which("ffplay") and os.getenv("SDL_AUDIODRIVER"):
            invoke(["ffplay","-nodisp","-autoexit","-loglevel","error",sound])
            log.append("Playback sink: " + os.environ["SDL_AUDIODRIVER"])
    content = "\n".join(log) + "\n"
    (out/"transcript.txt").write_text(content, encoding="utf-8")
    print(content, end="")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("new_directory", type=Path)
    cli.add_argument("--java", action="store_true", help="compare complete songs via Java Sound (JDK 17+)")
    cli.add_argument("--audio", action="store_true", help="render the target GM kit; see README")
    args = cli.parse_args()
    demo(args.new_directory.resolve(), args.java, args.audio)
