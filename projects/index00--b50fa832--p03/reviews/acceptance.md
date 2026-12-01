# Index00 independent V1 acceptance

Reviewer task `/root/r_archives`, project `20261201-b50fa832-P03`. Reviewed `3e89b39d0b992afc127fca88d4bf5c617ece8d05`, CLI SHA-256 `26f82bb943a3b3317a25ec03c1ca933942ea6cfa243abcffcaac8e4b328aff5b`. Independent runs on 2026-12-01 18:52–18:55 UTC used Linux x86_64, CPython 3.12.14 and FFmpeg 7.1.5. All mutations targeted the disposable work copy at `/tmp/r-archives-b50/P03`.

**Verdict.** CUE sector attribution, three export policies, exact PCM reconstruction, comparison and changed-sample localization passed. Verification accepted an unintended extra playable track and a wrong JSON type in the index ledger. Request delivery-verification repairs.

## Execution evidence

- `python -m unittest -v` returned `Ran 12 tests in 1.640s`, `OK`. 
- `sh evidence/real-audio-check.sh /tmp/r-archives-b50/voice` converted the installed Freedesktop channel recordings, compared image and split layouts, verified the export and rebuilt it. Its independent file comparison exited 0. Output included `{'equivalent': True, 'left_frames': 132772, 'right_frames': 132772}` and `reconstructed disc PCM sha256 bc4f10ac6431fa3ffdcc8ac5b557ba893e9bc4ed82e88f8c654d9ca422f7f283`. I ran `SDL_AUDIODRIVER=dummy ffplay -v error -nodisp -autoexit /tmp/r-archives-b50/voice/rebuilt.wav` to completion, exit 0. This exercised decoding and timed playback to the dummy sink. There was no loudspeaker listening test.
- I generated three stereo PCM WAV sources of 1,176, 588 and 589 frames. At global source frame *i* the samples were *(i, −i)*. A three-FILE CUE gives track 01 one sector of generated pregap, one of recorded pregap and one of program. Track 02 adds two generated sectors and one recorded sector, with program starting in the final file. Its 589-frame tail finishes one frame beyond the sector boundary. An equivalent single-file CUE placed its four index markers at source sectors 0, 1, 2 and 3. The independent byte oracle concatenated 588 silent frames, file A, 1,176 silent frames, file B and file C. Exact raw-disc SHA-256 was `2b74ebe756c5a4850fe5cfd5d7a8dd2e4dfb9ef69ea0c6d34e7aadbce02aed39`.
- `python /tmp/r-archives-b50/p03-review.py` drove `compare single.cue triple.cue`, then `export triple.cue del-<policy> --policy <policy>`, `verify triple.cue del-<policy>` and `rebuild del-<policy> <policy>.wav`. Every rebuild equaled the independently constructed PCM across 4,117 frames. Both CUE layouts compared equivalent. File frame counts were as follows.

| Policy | Lead-in | Pregap 01 | Track 01 | Pregap 02 | Track 02 |
|---|---:|---:|---:|---:|---:|
| previous | 1,176 | — | 2,352 | — | 589 |
| next | — | — | 1,764 | — | 2,353 |
| separate | — | 1,176 | 588 | 1,764 | 589 |

Flipping the high byte of the last right sample in next-policy track 02 correctly failed verification with `PCM mismatch at disc 4116, track-02.wav frame 2352, channel R: expected -2352, found -2096`. Standalone rebuild refused that track with `PCM SHA-256 mismatch` and left no destination WAV. These checks passed.

## Findings to retest

1. **Medium, unexpected playable file accepted.** In the clean real-audio delivery, copy `out/track-02.wav` to `out/track-03.wav`. Run `python index00.py verify /tmp/r-archives-b50/voice/split.cue /tmp/r-archives-b50/voice/out`. It returned exit 0 and `verified disc PCM sha256 bc4f10ac6431fa3ffdcc8ac5b557ba893e9bc4ed82e88f8c654d9ca422f7f283`. The source had only two tracks. A recipient importing the verified directory by filename receives surplus audio. Check for unexpected playable WAVs against the manifest's expected set, while allowing intentionally supported sidecars, and report the extra filename.
2. **Low, manifest field type silently changed.** In an exported manifest, replace `indices[0].track` from JSON integer 1 to JSON boolean true. Running `verify` against the original CUE still printed `verified disc PCM sha256 2b74ebe756c5a4850fe5cfd5d7a8dd2e4dfb9ef69ea0c6d34e7aadbce02aed39` and exited 0. Downstream typed readers receive a different value type. Manifest comparison in delivery.py line 133 uses Python's numeric equivalence. Validate exact JSON types and inventory schema before comparing ledger fields.
