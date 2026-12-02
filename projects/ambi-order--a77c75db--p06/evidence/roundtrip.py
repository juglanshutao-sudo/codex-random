"""All 16-bit W codes in both directions; independent Decimal expected PCM."""
import json
from decimal import Decimal, localcontext
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
import wave

CLI = Path(__file__).resolve().parents[1] / "ambi_order.py"


def load(path):
    with wave.open(str(path), "rb") as stream:
        return list(struct.iter_unpack("<4h", stream.readframes(stream.getnframes())))


def main():
    with tempfile.TemporaryDirectory() as directory, localcontext() as ctx:
        ctx.prec = 80
        root = Path(directory)
        initial = root / "initial.wav"
        w_codes = range(-32768, 32768)
        rows = [(w, 7, -16384, 8192) for w in w_codes]
        with wave.open(str(initial), "wb") as stream:
            stream.setparams((4, 2, 48000, len(rows), "NONE", ""))
            stream.writeframes(b"".join(struct.pack("<4h", *row) for row in rows))
        log = []
        for source, target in (("fuma", "ambix"), ("ambix", "fuma")):
            first = root / (source + "-first.wav")
            second = root / (source + "-second.wav")
            reports = []
            for src, dest, fmt in ((initial, first, source), (first, second, target)):
                proc = subprocess.run([sys.executable, str(CLI), "convert", str(src), str(dest),
                    "--from", fmt, "--clip", "saturate"], check=True, capture_output=True, text=True)
                reports.append(json.loads(proc.stdout))
            converted, returned = load(first), load(second)
            gain = Decimal(2).sqrt() if source == "fuma" else 1 / Decimal(2).sqrt()
            safe_diffs = []
            mismatches = 0
            direction_errors = 0
            for original, cross, back in zip(rows, converted, returned):
                ideal = round(Decimal(original[0]) * gain)
                remaining = (-16384, 8192, 7) if source == "fuma" else (8192, 7, -16384)
                mismatches += int(cross != (min(max(ideal, -32768), 32767), *remaining))
                direction_errors += int(original[1:] != back[1:])
                if -32768 <= ideal <= 32767:
                    safe_diffs.append(abs(original[0] - back[0]))
            log.append({"path": f"{source}-{target}-{source}", "codes": len(rows),
                "first_clips": reports[0]["clipped_w_samples"], "return_clips": reports[1]["clipped_w_samples"],
                "independent_reference_frame_mismatches": mismatches, "roundtrip_xyz_mismatches": direction_errors,
                "no_first_clip_codes": len(safe_diffs), "max_roundtrip_w_lsb_among_them": max(safe_diffs),
                "roundtrip_w_changed_among_them": sum(diff > 0 for diff in safe_diffs)})
            assert not mismatches and not direction_errors
            assert max(safe_diffs) <= (0 if source == "fuma" else 1)
        print(json.dumps(log, indent=2))


if __name__ == "__main__":
    main()
