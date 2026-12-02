"""Exercise an archivist's source-free handoff with real Freedesktop speech."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parents[1]


def run(*args, **kwargs):
    return subprocess.run(args, cwd=HERE, check=True, **kwargs)


def cli(*args, **kwargs):
    return run(sys.executable, "index00.py", *args, **kwargs)


def decoded(path):
    return run("ffmpeg", "-nostdin", "-v", "error", "-i", path, "-f", "s16le",
               "-c:a", "pcm_s16le", "-", capture_output=True).stdout


def main():
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        # The first trial decodes the two installed Ogg recordings and validates
        # independent single-image and split CUEs. Its outputs remain disposable.
        with tempfile.TemporaryDirectory(dir=root) as staging:
            sources = Path(staging) / "voice"
            run("sh", "evidence/real-audio-check.sh", sources, *sys.argv[1:])
            oracle = decoded(sources / "image.wav")
            expected = hashlib.sha256(oracle).hexdigest()
            for layout, policy in [("split", "previous"), ("image", "next")]:
                cli("export", sources / f"{layout}.cue", root / policy, "--policy", policy)
                cli("verify", sources / f"{layout}.cue", root / policy)
            shutil.move(sources / "out", root / "separate")

        for policy in ("previous", "next", "separate"):
            restored = root / f"{policy}.wav"
            cli("rebuild", root / policy, restored)
            if decoded(restored) != oracle:
                raise ValueError(f"independent FFmpeg PCM failed for {policy}")
            print(f"{policy}: all {len(oracle)//4} frames matched FFmpeg oracle {expected}", flush=True)

        # The source gap begins three sectors before the end of the first FILE.
        # Only those frames change position between previous and separate.
        report = json.loads(cli("compare-deliveries", root / "previous", root / "separate",
                                capture_output=True).stdout)
        gap, = [r for r in report["intervals"] if r["left"]["role"] == "recorded-pregap"]
        if (not report["equivalent"] or
                report["delivery"]["relocated_frames_in_common_extent"] != 3 * 588 or
                gap["left"]["output"] != "track-01.wav" or
                gap["left"]["output_frame"] != gap["disc_start"] or
                (gap["right"]["output"], gap["right"]["output_frame"]) != ("pregap-02.wav", 0)):
            raise ValueError("incorrect gap attribution")
        print(json.dumps({"comparison": report["delivery"], "recorded_gap": gap}, indent=2), flush=True)
        run("ffplay", "-v", "error", "-nodisp", "-autoexit", root / "next.wav",
            env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        print("FFplay completed the next-policy reconstruction through SDL dummy output.")


if __name__ == "__main__":
    main()
