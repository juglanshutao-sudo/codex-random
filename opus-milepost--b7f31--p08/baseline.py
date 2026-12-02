"""Record the observed gap between container duration and playable PCM."""
import json
import subprocess
from pathlib import Path
from make_demo import TRACKS

def baseline(folder):
    rows = []
    for name, _, samples, channels, _ in TRACKS:
        source = str(folder / (name + ".opus"))
        probe = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
            "stream=duration_ts,time_base", "-of", "json", source])
        pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-i", source,
            "-ar", "48000", "-f", "s16le", "-"])
        decoded = len(pcm) // (2 * channels)
        if decoded != samples:
            raise ValueError(f"{name} decoded {decoded}, generated {samples}")
        rows.append(dict(link=name, generated_samples=samples, decoded_samples=decoded,
                         probe=json.loads(probe)["streams"][0]))
    return rows

if __name__ == "__main__":
    print(json.dumps(baseline(Path(__file__).resolve().parent / "examples"), indent=2))
