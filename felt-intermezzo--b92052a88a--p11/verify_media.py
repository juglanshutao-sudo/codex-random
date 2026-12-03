"""Optional independent decode of every published PCM recording using FFmpeg."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent


def decode_recordings():
    results = []
    paths = [*sorted((ROOT/"demo").glob("*.wav")), ROOT/"v0/node-probe.wav"]
    for path in paths:
        probe = subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "stream=codec_name,sample_rate,channels,duration",
            "-of", "json", str(path),
        ])
        raw = subprocess.check_output([
            "ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-acodec", "pcm_s16le", "-",
        ])
        metadata = json.loads(probe)["streams"][0]
        expected_frames = round(float(metadata["duration"]) * int(metadata["sample_rate"]))
        if len(raw) != expected_frames * int(metadata["channels"]) * 2:
            raise ValueError(f"{path.name}: decoded byte count disagrees with duration")
        results.append({"file": str(path.relative_to(ROOT)), "decoded_bytes": len(raw),
                        "decoded_pcm_sha256": hashlib.sha256(raw).hexdigest(), **metadata})
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    results = decode_recordings()
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(results, indent=2)+"\n")
    for result in results:
        print(f"{result['file']}: {result['duration']} s, {result['decoded_bytes']} decoded bytes")
