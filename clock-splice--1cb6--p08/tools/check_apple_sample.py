"""Online integration check against the public Apple subtitle sample linked by yt-dlp #474.

Downloads only the VTT rendition into a temporary directory. No media is retained.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.request import urlopen

SOURCE = "https://devstreaming-cdn.apple.com/videos/streaming/examples/img_bipbop_adv_example_ts/s1/en/"
CLI = Path(__file__).resolve().parents[1] / "clock_splice.py"


def get(name):
    with urlopen(SOURCE + name, timeout=30) as response:
        return response.read()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("report", type=Path)
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        manifest = get("prog_index.m3u8")
        playlist = base / "prog_index.m3u8"
        playlist.write_bytes(manifest)
        names = [line for line in manifest.decode("utf-8").splitlines() if line and not line.startswith("#")]
        assert len(names) == 100 and all(re.fullmatch(r"fileSequence[0-9]+\.webvtt", name) for name in names)
        digest = hashlib.sha256()
        with ThreadPoolExecutor(max_workers=6) as pool:
            for name, data in zip(names, pool.map(get, names)):
                (base / name).write_bytes(data)
                digest.update(hashlib.sha256(data).digest())
        bundle = base / "reconstructed"
        subprocess.run([sys.executable, str(CLI), str(playlist), str(bundle)], check=True)
        track = bundle / "track.vtt"
        ledger = json.loads((bundle / "ledger.json").read_text())
        packets = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_packets", "-show_entries",
            "packet=pts,duration", "-of", "json", str(track)]))["packets"]
        timings = [[int(p["pts"]), int(p["pts"]) + int(p["duration"])] for p in packets]
        assert timings[:4] == [[8, 992], [1000, 1992], [2000, 2992], [3000, 3992]]
        assert timings == [[(c["start_ticks"] + 45)//90, (c["end_ticks"] + 45)//90] for c in ledger["cues"]]
        report = dict(source=SOURCE + "prog_index.m3u8", segment_count=len(names),
                      playlist_sha256=hashlib.sha256(manifest).hexdigest(),
                      ordered_segment_digest_sha256=digest.hexdigest(),
                      reconstructed_track_sha256=hashlib.sha256(track.read_bytes()).hexdigest(),
                      ffprobe_packets=len(packets), first_four_intervals_ms=timings[:4],
                      last_interval_ms=timings[-1], matched_ledger_intervals=len(timings),
                      adjacent_copies_removed=ledger["copies_removed"])
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
