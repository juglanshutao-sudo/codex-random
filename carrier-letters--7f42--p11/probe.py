"""V0 experiment: identical utterance and carrier, three bank widths."""
from pathlib import Path
import json
import numpy as np
from scipy import signal
from src.sound import RATE, carrier, flac, rms, speech, vocode


def envelope_similarity(a, b):
    frames = min(len(a), len(b)) // 240
    envelopes = [np.sqrt(np.mean(x[:frames*240].reshape(-1, 240)**2, axis=1)) for x in (a,b)]
    return float(np.corrcoef(*envelopes)[0,1])


def frequency_error(dry, wet):
    """Smoothed spectral shape distance, dB RMS over active frames at 24 mel points."""
    opts = dict(fs=RATE, nperseg=512, noverlap=384)
    freq, _, d = signal.stft(dry, **opts)
    _, _, w = signal.stft(wet, **opts)
    active = np.sum(abs(d)**2, axis=0) > .0002
    bins = np.geomspace(80, 9000, 25)
    def shape(z):
        p = np.stack([np.mean(abs(z[(freq>=lo)&(freq<hi)])**2, axis=0)
                      for lo,hi in zip(bins,bins[1:]) if np.any((freq>=lo)&(freq<hi))])
        db = 10*np.log10(p[:,active]+1e-9)
        return db-db.mean(axis=0)
    return float(np.sqrt(np.mean((shape(d)-shape(w))**2)))


def main():
    root = Path(__file__).resolve().parent
    words = "A red mitten rode up alone."
    dry = speech(words, "slt", root / "evidence")
    src = carrier("lift", len(dry), 117)
    pause = np.zeros(round(RATE*.4))
    clips = [dry, pause, src, pause]
    results = []
    for bands in (8, 20, 32):
        wet = vocode(dry, src, bands)
        clips.extend([wet, pause])
        results.append(dict(bands=bands, envelope_correlation=envelope_similarity(dry, wet),
                            spectral_shape_error_db=frequency_error(dry, wet),
                            rms=float(rms(wet))))
    flac(root/"evidence/probe.flac", np.concatenate(clips) * .8)
    report = {"line":words,"order":["dry","lift","8 bands","20 bands","32 bands"],
              "gap_seconds":.4,"analysis_line_seconds":len(dry)/RATE,"settings":results}
    (root/"evidence/probe.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report))
    assert all(s["envelope_correlation"] > .8 for s in results)


if __name__ == "__main__":
    main()
