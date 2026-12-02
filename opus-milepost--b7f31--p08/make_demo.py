"""Rebuild the two original calibration tones with FFmpeg and libopus."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
TRACKS = [("bell", 431, 6577, 1, 20), ("answer", 719, 12144, 2, 10)]

def build(folder):
    links = []
    for serial, (name, frequency, samples, channels, frame_ms) in enumerate(TRACKS, 11):
        path = folder / (name + ".opus")
        source = f"sine=frequency={frequency}:sample_rate=48000,atrim=end_sample={samples}"
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", source,
            "-ac", str(channels), "-c:a", "libopus", "-frame_duration", str(frame_ms),
            "-b:a", "96k", "-fflags", "+bitexact", "-flags:a", "+bitexact",
            "-serial_offset", str(serial), "-page_duration", "60000", str(path),
        ], check=True)
        links.append(path.read_bytes())
    (folder / "dialogue.opus").write_bytes(b"".join(links))

def build_surround(folder):
    # Distinct frequencies keep all six encoded channels active, including LFE.
    frequencies = (211, 277, 349, 71, 419, 503)
    tones = "|".join(f"0.1*sin(2*PI*{hz}*t)" for hz in frequencies)
    source = f"aevalsrc={tones}:s=48000:c=5.1,atrim=end_sample=9863"
    path = folder / "surround.opus"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", source,
                    "-c:a", "libopus", "-mapping_family", "1", "-b:a", "224k",
                    "-frame_duration", "20", "-fflags", "+bitexact", "-flags:a", "+bitexact",
                    "-serial_offset", "13", "-page_duration", "60000", str(path)], check=True)
    (folder / "programme.opus").write_bytes((folder / "dialogue.opus").read_bytes() + path.read_bytes())


if __name__ == "__main__":
    build(ROOT / "examples")
    build_surround(ROOT / "examples")
