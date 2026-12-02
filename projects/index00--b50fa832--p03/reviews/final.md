# Index00 independent final review

**Pass.** The three delivery-reading commands all rejected the two packages incorrectly accepted in V1. After removing the sources, the final CLI independently distinguished track ownership changes, an unequal-length valid delivery, and a corrupt delivery.

Reviewer task `/root/file_release` · Project `20261201-b50fa832-P03` · Reviewed source `107343ab1468bfb50ee5b07a8f9f17322b4691a2`. Tests ran on 2026-12-02 from 02:14 to 02:16 UTC, Linux x86_64 with CPython 3.12.14. Changes to delivery inventory, receipts, audio and source availability used only disposable copies.

| Acceptance item | Decision and observed output |
|---|---|
| Full suite | Pass. `python -B -m unittest -v` ran 21 tests in 4.388 s, all passed. This includes frozen V1 receipts, duplicate JSON keys, integer-versus-float representation, disguised WAVE sidecars, nested output, recorded silence versus generated silence, and a changed right-channel value in a valid second delivery. |
| Extra playable file from V1 | Pass. I copied the exported `track-02.wav` to `track-03.wav` in a clean two-track package. Source-backed `verify`, source-free `rebuild` and `compare-deliveries` each exited 2 with empty stdout and `unexpected delivery file: track-03.wav`. A legitimate text sidecar in the restored package passed verification. |
| Boolean field from V1 | Pass. In the same delivery I changed only `indices[0].track` from integer 1 to JSON boolean true. The same three commands each exited 2 with empty stdout and `manifest indices.track must be an integer >= 1`. Failed rebuilds left no WAV. |
| Source-free ownership comparison | Pass. From the first review's three-source ramp I exported previous-policy and separate-policy packages, removed the disposable source files and CUE, then rebuilt both. All 4,117 stereo frames matched an independent raw PCM concatenation, SHA-256 `2b74ebe756c5a4850fe5cfd5d7a8dd2e4dfb9ef69ea0c6d34e7aadbce02aed39`. The comparison returned equivalent audio, roles and indices. My per-frame count of positions changing playable filename or local offset was 2,940, exactly matching the JSON report. |
| New two-frame tail beyond a sector boundary | Pass. Before removing the sources I appended two stereo frames (101, −101) and (202, −202) to the 589-frame third source and exported an independently valid package. Its rebuild equalled the baseline bytes plus the two frames. Comparison against the shorter separate-policy package exited 1. The new `right-only` interval began at disc frame 4,117, had length 2 and pointed to `C.wav` frame 589 and `track-02.wav` frame 589. Subsequently altering the last physical output byte without regenerating the package made comparison exit 2 with empty stdout and `track-02.wav: PCM SHA-256 mismatch`. |
| Real speech handoffs | Pass. `python -B evidence/compare-handoffs.py` reconstructed all 132,772 frames under previous, next and separate ownership. Each matched an independent FFmpeg decode with SHA-256 `bc4f10ac6431fa3ffdcc8ac5b557ba893e9bc4ed82e88f8c654d9ca422f7f283`. The 1,764-frame recorded gap moved from track 01 offset 63,504 to pregap 02 offset 0. FFplay completed the next-policy reconstruction through SDL's dummy output. |

The independent harness at `/tmp/file-release-20261202/P03/probe.py` used the V1 reviewer's `A.wav`, `B.wav`, `C.wav` and `triple.cue`. The frame oracle inserted 588 silent frames before A and 1,176 before B, followed by C. Representative fresh-directory commands follow.

```sh
python -B index00.py export source/triple.cue previous --policy previous
python -B index00.py export source/triple.cue separate --policy separate
python -B index00.py verify source/triple.cue previous
python -B index00.py compare-deliveries previous separate
python -B index00.py rebuild separate rebuilt.wav
python -B evidence/compare-handoffs.py
```

The two V1 findings are closed. The tests covered file attribution, playable-file positions and PCM equality. The Freedesktop speech input was real, with reviewer-generated and project-generated CUE layouts in the respective experiments. Dummy playback exercised decoding and timing only.

