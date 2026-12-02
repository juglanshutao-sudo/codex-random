# P12 independent playback and score review

Reviewer `media`, product owner P12, 2026-12-01. Frozen revision `4a3829d0` extracted with git archive. Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, FFmpeg/ffplay 7.1.5, Chromium 156.0.8078.79.

## Playable releases

Rendered each movement using `python cadence.py render <movement> --out render/<movement>`. The public CLI produced 147, 93 and 68 attacks over 31.0, 36.7 and 42.7 seconds. Played each fresh WAV at normal speed from start through automatic exit using `SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE=<capture> ffplay -nodisp -autoexit -nostats render/<movement>/audio.wav`. ffplay named the SDL disk audio driver. All three real players returned successfully. After the driver's initial 2,048 frames, emitted interleaved PCM matched the master exactly for every overlapping frame. Bobbin and Afterlight disk sinks ended 1,084 and 958 frames short respectively in the almost silent tail. Undertow contained the whole master. The final 50 ms peak was at most one 16-bit unit in every master.

Played all three masters and all three supplied portable MP3s using Chromium's native audio element and Web Audio, including pause, midpoint seek, resume and seek just before the closing cadence. Ran `python tests/playback.py render --chromium /usr/bin/chromium` with local browser sockets enabled after the default workspace denied Chromium's crashpad socket. All six reached `ended=true` without a media error. For the fresh WAV files, signal RMS at opening/midpoint/cadence was 0.068/0.154/0.170 for Bobbin, 0.105/0.162/0.266 for Undertow and 0.174/0.249/0.227 for Afterlight. The MP3s also gave nonzero signal at all three positions. Decoding them with FFmpeg produced the exact playable frame counts of the masters, with left/right audio correlations above 0.999994 on the fresh renders. Browser-displayed MP3 durations can differ by up to 0.127 s.

No physical audio device appeared under /dev/snd or /proc/asound. These observations measure software playback and waveform content. They do not certify a human listener's aesthetic response or acoustic playback.

## Content, clocks and PCM readback

I independently evaluated the phase function at frame minus/plus one-half for every event in each CSV, without importing the score or renderer. Each reported beat lay in the bracket. All voices had strictly increasing frame numbers and shared both endpoints. The same midpoint beat occurred at 13.7883 and 14.5000 s in Bobbin, at 15.4992, 17.0000 and 17.9212 s in Undertow, and at 18.2769, 19.5000 and 20.1079 s in Afterlight. The landing frames were 1,278,900, 1,499,400 and 1,719,900 respectively. The attacks thus diverge across the central phrase and combine again on the last chord.

Read the WAV container and interleaved PCM independently. All three were 44,100 Hz, signed 16-bit stereo. Peak 0.84, absolute channel means below 0.000067, and the last 20 ms silent on every master. The first sample exceeding one PCM unit was frame 2 in all three; the ledger correctly uses the envelope start at frame zero. Per-channel whole-piece RMS was 0.1095/0.1011, 0.1459/0.1330 and 0.1559/0.1399. The first 200 ms after each landing had clear energy in both channels. A Hann FFT at 0.9 s into the final chord resolved 74/294/588 Hz for Bobbin's octave-separated D, dominant 220 Hz with 660 Hz harmonic for Undertow's sustained A, and 220/294 Hz plus higher partials for Afterlight's A/D sonority. The products have distinguishable attacks, register and decay. PCM SHA-256 matched each manifest. The example beat ledgers matched the default renders byte for byte.

## Controls and decision

Repeated Bobbin with seed 17 and obtained bit-identical WAV and CSV. Seed 18 changed both files while preserving all attack frames. Repeated independent ledger/PCM checks at the 12 s and 60 s duration limits, maximum and minimum seeds, and a fractional duration of 17.237 s. Observed frame error stayed at or below 0.5. Existing take refusal left the original WAV intact. NaN, infinity, 11.99 s, seed −1 and seed 4294967296 each exited 2 without creating an invalid take.

Pass at the supplied revision. No corrective action for owner P12. Hardware listening remains unverified. The portable MP3 measures as a faithful audition copy; the indexed WAV is the sample-accurate artifact.
