"""Decode the exact reported byte slice of each real link with FFmpeg."""
from io import BytesIO
import json
from pathlib import Path
import subprocess
from milepost import audit

ROOT = Path(__file__).resolve().parent


def verify(path):
    raw = path.read_bytes()
    report = audit(BytesIO(raw))
    rows = []
    for link in report["links"]:
        chunk = raw[link["byte_start"]:link["byte_end"]]
        probe = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
            "stream=channels,sample_rate,channel_layout", "-of", "json", "-i", "pipe:0"], input=chunk)
        stream_info, = json.loads(probe)["streams"]
        samples = subprocess.check_output(["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "s16le", "-"], input=chunk)
        count, rem = divmod(len(samples), 2 * stream_info["channels"])
        if rem or stream_info["sample_rate"] != "48000" or count != link["playable_samples"]:
            raise ValueError(f"PCM discrepancy for {link['serial']}")
        rows.append(dict(serial=link["serial"], bytes_s16le=len(samples), decoded_samples=count,
                         ledger_samples=link["playable_samples"], **stream_info))
    return rows


if __name__ == "__main__":
    print(json.dumps(verify(ROOT / "examples/programme.opus"), indent=2))
