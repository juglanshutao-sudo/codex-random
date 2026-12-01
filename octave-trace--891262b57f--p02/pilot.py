"""V0 feasibility: two prespecified stationary signals, independent of main seeds."""
import csv
import sys
from pitch import synth, analyze, cents_and_events

if __name__ == "__main__":
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(["odd_db", "end_sec", "reference_hz", "estimate_hz", "error_cents", "octave_event"])
    for odd in (0, -30):
        t, f, _, _ = analyze(synth("inverse", 220, 20, odd, 0, master_seed=991))
        cents, event = cents_and_events(f, 220)
        for ti, fi, ci, ei in zip(t, f, cents, event):
            w.writerow([odd, f"{ti:.3f}", 220, f"{fi:.4f}", f"{ci:.3f}", int(ei)])
