# Independent final review · Porcelain Hours

**Pass for release of edition 811.** The 4:04 stereo recording, lossless master, event score, offline renderer and synchronized score follower passed independent rechecks. The proposed human recognition study has **0 of 5 completed responses**. Whether at least three listeners recognize the return is open.

Reviewer `/root/release_music` tested project `20261201-b50fa832-P10` from an archive of `3661efbbc1c7f648eac08dfd9c9628957fdeb022` on December 2, 2026 UTC. The environment used Linux, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, FFmpeg 7.1.5 and Chromium 156.0.8078.79. This reviewer had no role in composition or implementation.

## Release checks

| Workflow | Fresh result |
|---|---|
| Reproduce the release | `sh verify.sh /tmp/ember-rmusic-release` exited 0. All ten unit tests passed. Rendering the published score, rendering seed 811 and restoring the shipped FLAC each produced the same 70,272,044-byte WAV. Its SHA-256 was `ab74efd9d12f5796fdbb4afaf6ff884a40db8b72c4578fbfd9248b00ed1c4a66`. FFprobe identified 11,712,000 frames of 48 kHz, stereo, 24-bit PCM. This closes the V1 distribution finding. |
| Regenerate different takes | Seeds 73 and 2601 gave different WAV digests. Their mean absolute differences from 811 in one-second level over 120–165 s were 1.7653 and 1.8653 dB. Fourfold oversampling measured −1.8 dBTP. |
| Play the edition and prepare the blind handout | FFplay's file-backed SDL output reproduced all 11,712,000 Opus-decoded stereo frames. Their PCM16 SHA-256 was `bf7ebe75e4978bc276725873315eb4a43e363bcf15424b3eb514ca96b3af3965`. The anonymized handout retained identical decoded PCM and only an encoder tag. This run used software audio output. |
| Revisit the destructive V1 case | I recreated the V1 reviewer's two-event input and hard-linked a different output filename to it. `python porcelain.py render output-alias.wav --score own-score.csv --rate 24000 --solo Cobalt` exited 2 with “input and output refer to the same file.” Both names still identified the original inode. Its SHA-256 remained `ff9c650ad7cbd91cd756e8afd2ca2c896c9fa7a8cafa0356e032327abf9c3964`. The finding is closed. |
| Use the score during playback | `python evidence/check-score-view.py` passed from the frozen archive over localhost. I also exercised separate 390 × 844 touch-enabled and 1100 × 820 desktop Chromium sessions. At 127.27 s the highlighted event was Crackle C5 at 126.88 s. At 229.25 s it was Cobalt's held G3 at 229.00 s. Each matched a separate CSV lookup. Keyboard selection while paused preserved pause, and changing passages during playback preserved playback. I inspected both captures. [Phone](score-phone.png) · [Desktop](score-desktop.png) |

## Recorded opening and final answer

I decoded the FLAC itself and measured the dominant frequency in a 400 ms Hann window beginning 80 ms after each indicated attack. The independent signal check used FFmpeg to downmix to 24 kHz mono, a 65,536-point FFT and the largest spectral bin between 80 and 700 Hz.

| Phrase | Attack times in seconds | Measured peaks in Hz |
|---|---|---|
| Opening | 3, 4.8, 5.4, 7.8 | 293.70, 440.19, 349.37, 329.96 |
| Closing answer | 220, 222.25, 223, 226, 229 | 195.92, 293.70, 233.28, 220.09, 195.92 |

All nine peaks fell within 1.72 cents of the published pitches. The recording carries the opening leap and two falls into a lower, slower answer, then adds the held fifth attack.

## Acceptance scope

The registered user action and the discovery card's minimum scope specify a complete three-movement composition, six vessels, a chosen performance and a reproducible score. The earlier independent review allowed the perception question to remain explicitly open. Evidence above establishes that the issued composition and its playable editions meet that release scope. The [discovery card](../../../_lab/batches/20261201-b50fa832/discovery/creative.json) separately calls for at least three of five first-time listeners to recognize the opening's return. The panel remains outstanding. A claim that the perceptual test passed, or that all validation ambitions were met, requires five eligible responses following the [protocol](../study/facilitator.md). No human responses, listening-room observations or listener ratings were collected here.
