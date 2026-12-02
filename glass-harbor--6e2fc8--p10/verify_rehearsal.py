"""Verify separately printed stems and the isolated beats against encoded audio."""
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
from verify import ROOT, read_wav


def main():
    with tempfile.TemporaryDirectory() as tmp:
        parts = []
        for voices in ("keel", "rail", "lamp", "keel,lamp", "keel,rail,lamp"):
            path = Path(tmp) / (voices + ".wav")
            subprocess.run([sys.executable, str(ROOT / "rehearse.py"), "03-afterimage",
                            "--from", "26", "--to", "36", "--voices", voices, "--out", str(path)],
                           check=True, capture_output=True)
            parts.append(read_wav(path))
        assert all(x.shape == (240000, 2) for x in parts)
        err = np.max(abs(sum(parts[:3]) - parts[-1])) * 32768
        assert err <= 2
        assert np.max(abs(parts[0] + parts[2] - parts[3])) * 32768 <= 1
        album = read_wav(ROOT / "release" / "03-afterimage.wav")[26*24000:36*24000]
        assert np.array_equal(album[288:-288], parts[-1][288:-288])
        assert np.array_equal(parts[3], read_wav(ROOT / "rehearsal" / "outer-pair.wav"))
        assert np.max(abs(parts[-1][[0,-1]])) == 0
        # Estimate relative pitch from each isolated channel. Each fit spans a
        # long sustained region, away from either attack or finger release.
        def peak(data, start, end, channel):
            x = data[round(start * 24000):round(end * 24000),channel]
            q = abs(np.fft.rfft(x * np.hanning(len(x)), n=len(x)*16))
            return np.argmax(q) * 24000 / (len(x)*16)
        gaps = [abs(peak(parts[0],a,b,0)-peak(parts[2],a,b,1)) for a,b in ((1.15,3.7),(6.25,9.15))]
        assert 2.5 < gaps[0] < 5 and gaps[1] < 1
        print(f"Three stems recombine within {err:g} PCM LSB; reference master window exact beyond 12ms fades.")
        print(f"Independent left/right FFT separation: {gaps[0]:.3f} Hz in the first duet, {gaps[1]:.3f} Hz in the second.")
        print("Shipped isolated duet equals regenerated rehearsal take; both endpoints zero.")
if __name__ == "__main__":
    main()
