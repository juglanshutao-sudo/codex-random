# P11 · independent signal and workflow review

Reviewer: P16 lead. Reviewed snapshot 515fdc0 in an isolated temporary export on 2026-12-01. No project files were changed.

## Reproduction

Ran the renderer on the seven-section supplied score into a fresh directory. The rendered WAV and cue ledger both matched the supplied files byte-for-byte. The independent PCM decode counted 880,000 stereo frames at 32,000 Hz. Left/right RMS were 4788.90 and 4788.49 PCM counts. The side-to-mid energy ratio was −12.95 dB. The supplied inspector accepted 23 spectral probe locations and six section boundaries and reported peak −8.442 dBFS, zero clipped samples and matching ledger. All four tests in test_score.py passed. This was a digital signal examination.

## Finding P11-P1 · stereo delivery can silently fail inspection

For the bundled score, copied the original timing ledger and decoded the WAV as a little-endian int16 frames × 2 array. Replacing the entire right channel with zeros and re-encoding at the original rate preserved the header and file duration. Running inspect_cue.py on that take still returned pass=true, with RMS [−16.704, −240.0] dBFS, 23 passing spectral probes and six passing seams. Replacing the right channel with an exact copy of the left also passed [−16.704, −16.704] dBFS. Both destroy the intended stereo spatial motion in sections with high stereo settings. A stereo header and a spectrum summed across channels currently pass either form of corruption.

Acceptance for a repair: the intact supplied take passes, the silent-right take fails, the duplicated-left take fails for this score, and a deliberately centered score with stereo zero throughout is accepted. Rendering the source remains deterministic. A score-aware mid/side energy check in a sustained, wide section could make stereo behavior legible alongside the existing tests. Keep the zero-stereo centered case and very short transitions in mind when choosing thresholds.

## Extent

The original delivered WAV has stereo content, its timing checks agree, and it regenerates. This finding concerns the verifier's positive delivery verdict for corrupted stereo exports. No listener-perception inference was made.
