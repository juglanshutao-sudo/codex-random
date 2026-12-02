# Album Balance

Render ordered WAV or FLAC tracks into a 24-bit WAV release with a single shared gain. A quiet interlude keeps its relationship to a loud opening track. The release contains each track separately and a JSON receipt for the entire programme.

**Listen to the example.** Python 3.11+ and FFmpeg/ffprobe with the ebur128 true-peak filter are required. The release was tested on Linux with FFmpeg 7.1.5. Run these commands inside this directory.

```sh
python3 demo.py felt-and-glass
python3 album.py felt-and-glass/01-felt.wav felt-and-glass/02-glass.wav -o master --target -18 --ceiling -1
ffplay -nodisp -autoexit master/001.wav
```

For your own album, pass filenames in playback order. The tracks play back to back. Every input must contain one mono or stereo audio stream with identical channel count and sample rate across the set. Supported rates are 44.1, 48, 88.2 and 96 kHz. The output directory must be new and its parent must exist. Short or silent tracks may accompany a measurable album. Individual measurements below the meter gate appear as JSON null. An entirely unmeasurable album exits with code 2.

## Reading the receipt

The ordered decode forms one sample-contiguous programme. Each track and the complete programme pass through FFmpeg’s BS.1770 ebur128 meter. The joint integrated result includes gating across track boundaries. The loudest true peak across continuous playback **and** isolated tracks sets the gain ceiling. The command applies the smaller of the target gain and peak headroom minus 0.11 dB. It renders static gain in double precision, then decodes every delivered file and measures it again. A peak-limited release reports the achieved LUFS. A target-met release must measure within 0.15 LU of the requested target. The test suite independently checks the gate result with the separate libebur128 implementation and compares every demo sample with the intended gain.

`master/report.json` records before/after LUFS and dBTP, decoded frame counts, source PCM fingerprints and SHA-256 of each rendered file. The two-movement demo measured −24.8 LUFS before processing and −18.0 LUFS after +6.8 dB. Its two tracks contain 88,200 stereo frames each. [Full receipt](evidence/demo-report.json)

## Operating limits

The working directory created beside the destination contains temporary 64-bit PCM decodes of both inputs and outputs as well as the release. Allow roughly 22 bytes per channel per input frame. Original files remain read-only. The final directory appears after output checks succeed. The sibling lock serializes cooperating writers. A hard process or machine stop may leave scratch files and a lock containing the writer PID. Inspect the process before removing a stale lock. Outputs are numbered in play order. Embedded art, metadata, cue sheets, sample-rate conversion and multichannel mastering are outside this release's scope.

## Evidence and provenance

The use case comes from documented album-gain and playback-tag workflows. Mastering for players without album-gain tags motivates rendering the common gain into PCM. The sources establish the workflow. Adoption of this CLI has yet to be measured.

- ffmpeg-normalize documents album-batch operation, two-pass analysis and preservation of relative dynamics. This implementation records both standalone-track and join peaks. Upstream offers broader conversion options. README blob c7d259171d2b12dd4e4c39d701c80e810388b3e5. [ffmpeg-normalize](https://github.com/slhck/ffmpeg-normalize)
- loudgain documents album-level ReplayGain 2 measurement and metadata writes. Its tagged playback preserves original samples. This CLI produces numbered WAVs usable without a tag-aware player. README blob cb630bb264e050d7263b4a63dc4a4fa01a341f27. [loudgain](https://github.com/Moonbase59/loudgain)
- pyloudnorm documents an independent BS.1770 meter and normalization routines. It offers a Python signal-processing API. Here FFmpeg performs the metering and rendering, with a PCM-level independent check in the verifier. README blob 3d59317cef91973d1dfdb6954f144099ad107fdd. [pyloudnorm](https://github.com/csteinmetz1/pyloudnorm)

The discovery team read those READMEs on 2026-12-01 UTC. No upstream implementation or sample audio is included. The short music, synthesis script and project code were written for this batch. FFmpeg is invoked as an external installed program. The optional reality check decodes two sounds from the installed freedesktop sound theme. Reuse of those sounds is subject to that package's per-file licensing. Only measurements are distributed.

## Reproduce the checks

```sh
python3 verify.py
# Debian with sound-theme-freedesktop installed
python3 verify.py --real
```

The checks also require libebur128 (Debian package libebur128-1). The tests exercise the original score at two target settings, silence, a broken second input and an existing destination. They compare sample counts, hashes, common gain and integrated LUFS. The optional real example uses alarm-clock-elapsed and phone-incoming-call converted to stereo 48 kHz lossless FLAC before invoking Album Balance. [Recorded output](evidence/verification.txt)

## Development record

| Stage | Goal and change | Check | Remaining |
|---|---|---|---|
| V0 | Check the installed meter on real and unmeasurable signals | FFmpeg loudnorm returned −9.37 LUFS / −5.73 dBTP on alarm-clock-elapsed. A 0.3-second silent signal returned −inf for both metrics. | Link track boundaries without resetting the gate. |
| V1 | Decode one timeline, meter joint and separate peaks, render one gain, stage a complete release, then remeasure delivered samples. | Original two-part score, independent PCM comparison, real sounds and negative cases. | Independent review and follow-up. |

Owner /root/p06, slot P06, batch 20261201-7c41e938. Category C, audio production utility.

### Review fixes and playback diagnostics

V2 addressed the clipped terminal impulse reproduced by reviewer P07. The peak meter now receives an extra half second of zeros to drain its interpolation filter. This padding only reaches the peak measurement. Loudness gating, track duration and the rendered files still use the original samples. P04 independently re-tested b34a71b with two additional impulse lengths and signs. [Original review](reviews/p07.md) · [Independent retest](reviews/p04.md)

V3 adds a decision ledger to the existing receipt. Under `gain_decision`, compare the gain required for the target with the peak budget. Their difference after applying the constraint is the unrealized gain. The input and output witnesses identify the continuous programme and every standalone track tied for the highest displayed peak. For a uniquely continuous maximum the renderer also meters adjacent pairs and lists any that attain that same rounded dBTP reading. Track IDs start at 1. Multiple matches are possible, and an empty pair list leaves localization unresolved.

Run `python3 test_join.py` to generate three 48 kHz tracks with a discontinuity between tracks 2 and 3. The loudest isolated input measured −2.6 dBTP. Continuous playback reached −1.7 dBTP, so the requested −2 dBTP ceiling required a common −0.41 dB gain even though all isolated tracks appeared below the ceiling. Both witnesses named pair [2, 3]. The rendered peak measured −2.1 dBTP. This identifies a specific transition the engineer can edit if more album gain is needed. [Decision ledger](evidence/join-test.json)

Run `python3 -m unittest -v test_terminal` for the terminal-impulse regression. The retained operational limits are the tested mono/stereo rates, local scratch storage and FFmpeg's meter resolution. The receipt records meter readings to 0.1 dB.

[独立评审与复验](reviews/README.md)
