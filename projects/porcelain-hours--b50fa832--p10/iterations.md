# Rehearsal ledger

## V0 · Six seats at full density

The test was whether independent ringing voices could occupy different stereo seats through a 45-second passage without a clipped master. The small study in `evidence/spike.py` uses a repeated six-seat figure, four modal partials per seat, seeded mallet strength and onset spread. It renders in memory at 24 kHz. Run `python evidence/spike.py` to reproduce the three floating-point hashes and one-second envelopes in [the raw observations](evidence/v0.json).

Four-times oversampled peaks measured +7.088 dBFS for 73, +6.589 for 811, and +6.100 for 2601. This version failed the target of −1 dBTP or lower. The shared partial recipe also gave the seats the same material identity when transposed. A gain budget, a distinct recipe per vessel, and room for the final ring therefore became part of the full rendering design. Musical intelligibility was still unknown.

## V1 · Edition 811

The complete 4:04 score adds a withheld fifth note, eight harmonically directed turns and a transposed return for solo Cobalt. The six modal designs, seat positions, three interacting rhythmic groups, separate room bus and performance-wide gain were composed together. The compact edition is the complete 244 seconds. The 70,272,044-byte stereo PCM master is reproducible from the issued 220-strike score.

The seeded render and a separate render from published CSV had PCM SHA-256 `1515453940331b149e1df4dc1e7e33df0811d8e3634f0763b1542bd4a844f8aa`. Onsets, attack types and velocities vary by seed. Over 2:00–2:45 the average absolute change in one-second RMS level was 1.7653 dB for seed 73 and 1.8653 dB for seed 2601 against 811. All three peaks measured −1.8 dBTP. The opening, wheel and return had 35, 159 and 26 strikes and RMS levels of −25.87, −19.42 and −26.04 dBFS. The last 0.67 seconds were digital silence after the decay. FFmpeg's EBU meter returned −17.9 LUFS integrated and an 11.0 LU loudness range.

FFplay routed the complete shipped Opus into SDL's file-backed audio device. The 11,712,000 decoded stereo frames were byte-identical to the captured player output after its initial 2,048 and final 512 silent frames. This is playback-path and signal evidence. The five-listener threshold proposed at discovery remains unmeasured. A listener can test the return by hearing the full work once before reading the cue table.

Environment: Linux x86-64, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, FFmpeg/FFplay 7.1.5. [Signal audit](evidence/performance.json) · [unit output](evidence/tests.txt) · [SDL output](evidence/playback.log). The complete reproduction command is `sh verify.sh /tmp/porcelain-verification`.
