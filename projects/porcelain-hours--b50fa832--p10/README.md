# Porcelain Hours · 瓷时

A four-minute chamber piece for six imaginary porcelain vessels. Two knocks ask permission. A bowl answers with four notes and leaves the fifth hanging. After a dance in which six different surfaces take up the argument, a dark, heavy bowl has the room to itself.

**[Play edition 811](edition/porcelain-hours.opus)** · 4:04 · stereo Opus · 3.2 MiB. **[Get the lossless master](edition/porcelain-hours.flac)** · 48 kHz, 24-bit stereo FLAC · 12.6 MiB. **[Follow the score](edition/follow.html)** to watch the attacks or seek to the three movements and the closing answer. Open the score follower from a local copy of the `edition` folder or serve it using the instructions below.

For a blind first hearing, the facilitator should prepare the neutral handout before the listener sees the cue table. The [facilitator protocol](study/facilitator.md) and [blank response form](study/listener.txt) are ready. The five-person recognition study has **zero completed responses**.

| Time | Music |
|---|---|
| 0:00–1:12 · An empty place | Moon gives two dry knocks. In its reply, D leaps up to A, falls to F, then leans on E. In the breathing space between phrases, Foot starts answering from below. |
| 1:12–2:48 · Turning wheel | Eight twelve-second turns. Follow Foot's low note as the two middle bowls pass the melody. The sharp strokes toward the sides cross its rhythm. Listen for a paired grace stroke in turns three through seven. |
| 2:48–4:04 · The last vessel | The players hand the opening phrase from seat to seat, then depart. At 3:37 Cobalt repeats the knocks. Its answer begins on G, stretches the opening rhythm, and settles on its fifth note at 3:49. The last sound is the body of the bowl draining into the room. |

## Listen with the score

Open `edition/follow.html` in a modern browser with the adjacent audio and `811.js` in place. Alternatively, run `python -m http.server 8000 --bind 127.0.0.1 --directory edition` from the project root and open `http://127.0.0.1:8000/follow.html`. The player follows the audio clock. Each attack has its onset, vessel, sounding pitch, touch and phrase. Select “Cobalt’s return” to hear the second pair of knocks at 3:37, or “Final answer” to start at the lower G. Passage buttons preserve the current play or pause state.

The 220 displayed attacks come from the published CSV. Regenerate the browser data with `python score_view.py`. The optional browser exercise `python evidence/check-score-view.py` requires Chromium, Python Playwright and a local listening socket.

## Restore the issued WAV

Play the FLAC directly in a lossless-compatible player. To obtain the exact stereo PCM24 WAV, use Python 3.9+ and an FFmpeg executable on your path. This operation is independent of NumPy, SciPy and the synthesis environment.

```sh
python restore.py porcelain-hours.wav
```

The decoder checks the complete WAV SHA-256 before publishing the file. The issued WAV is 70,272,044 bytes with digest `ab74efd9d12f5796fdbb4afaf6ff884a40db8b72c4578fbfd9248b00ed1c4a66`. The distributed FLAC has SHA-256 `4798125741cbc9ec20df6b60072abe230f00641a6e78f129cced6d5e065cdacb`. Score writing, rendering and restoring stage their output in the destination directory. A successful operation replaces the named destination. Failed writes preserve an existing destination. Rendering rejects a score and WAV that refer to the same file, including hard links.

## Record a performance

From this directory, use Python 3.12 with the pinned NumPy and SciPy builds. FFmpeg 7.1 with libopus and FFplay is needed for encoding or playback verification. The composition and PCM renderer work offline after the two Python dependencies are installed. There are no samples, soundfonts, services or fixture recordings.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python porcelain.py render porcelain-hours.wav --score edition/811.csv
ffplay -nodisp -autoexit porcelain-hours.wav
```

A different integer seed selects the optional reflection placements, grace-note positions, two rim-rhythm variants per turn and the touch and timing of their players. The first and last solo phrases, the wheel's harmonic progression and the cadence stay written. Seed 73 and seed 2601 are tested alternate takes.

```sh
python porcelain.py score take73.csv --seed 73
python porcelain.py render take73.wav --score take73.csv
python porcelain.py render cobalt.wav --score take73.csv --solo Cobalt
python porcelain.py render study.wav --seed 2601 --rate 24000
```

The available rates are 24, 44.1 and 48 kHz. Solos retain their places in the full timeline and are independently peak-normalized. They are convenient for studying a part. The [section timetable](edition/sections.csv) is in seconds. Edit [811.csv](edition/811.csv) and replay it to change any individual strike. The renderer accepts time-ordered rows with an onset in seconds, a case-sensitive bowl name, an equal-tempered MIDI note (A4 = 69), a gain, a touch and a free-text phrase label. The five touches are felt, knuckle, rim, edge and held. The score is an event list, so a replay requires no seed.

## Ensemble and room

| Bowl | Where to listen | Sound |
|---|---|---|
| Moon | Just left of center | A long, gently beating core and rounded attack |
| Foot | Near center, low | A pot struck on its base, with a short low fifth above the fundamental |
| Celadon | Right | A clear octave over the body tone |
| Lip | Far left | A hard, fast rim with a conspicuous inharmonic second mode |
| Cobalt | Just right of center | The longest decay, a dark fifth inside the note |
| Crackle | Far right | Very short, dry, clustered upper partials |

Each voice has five damped modes, a split fundamental, its own inharmonic ratios and decay profile. A short pitch relaxation and a deterministic impact transient shape the attack. Upper modes above 46% of the sample rate are removed. A separate room bus supplies nine stereo reflections. The renderer measures the mix at four times its sample rate, applies one gain to the whole performance, and packs signed little-endian PCM24. Gain is constant through each take, preserving the written dynamics.

## Reproduce the checks

```sh
python -m unittest -v
sh verify.sh /tmp/porcelain-verification
python evidence/spike.py
```

Run the shell check from this directory with a new or empty output directory. Allow roughly 500 MiB of temporary disk and 1.5 GiB RAM. It renders four masters, compares the restored WAV byte-for-byte with the score-driven take, checks the alternate takes' middle-section envelopes, and measures peaks and section levels. It checks the neutral handout's decoded PCM against the issued Opus and compares every played PCM frame at FFplay's SDL disk output with that decode. On a machine with a sound device, the direct FFplay command above plays to speakers. The recorded check used a software output device. [Full verification output](evidence/v3-full-verification.txt) · [score-follower playback check](evidence/v3-browser.txt)

The [performance measurements](evidence/performance.json), [independent FFmpeg loudness measurement](evidence/loudness.txt), [format probe](evidence/master-probe.json) and [iteration notes](iterations.md) accompany the score. Identical PCM was tested in the recorded Python, NumPy and SciPy environment. Floating-point library and CPU differences can affect the low bits elsewhere.

## Sources and credits

The five-note subject, the players' parts, all modal ratios and decay envelopes, and the published recording were made for this work. No reference score, recording, code or sample is incorporated.

- Steve Reich describes a fixed rhythmic figure against a partner who shifts its entry. The wheel applies a stepped rotation to an original pitch contour over written bass changes. [Los Angeles Philharmonic, *Clapping Music*](https://www.laphil.com/works/clapping-music)
- SuperCollider documents resonance with independent frequencies, amplitudes and 60 dB decay times. Those three properties informed the synthesized vessels. [SuperCollider, *Klank*](https://doc.sccode.org/Classes/Klank.html)
- SuperCollider's non-realtime guide explains how a timestamped score can be rendered apart from the playback clock. The CSV similarly contains every attack before recording begins. [SuperCollider, *Non-Realtime Synthesis*](https://doc.sccode.org/Guides/Non-Realtime-Synthesis.html)
- Generative.fm documents distinct listening and recording workflows. This edition supplies a finished performance as well as the score used to make it. [Generative.fm introduction](https://docs.generative.fm/docs/introduction)
- External tools are installed separately. NumPy and SciPy use BSD licenses. FFmpeg licensing depends on its build. [NumPy](https://numpy.org/doc/stable/license.html) · [SciPy](https://scipy.org/about/) · [FFmpeg](https://ffmpeg.org/legal.html)
