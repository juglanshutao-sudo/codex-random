# Edition history

The canonical seed is 1843 at 24 kHz stereo. The normal entry point is `python sundial.py --out NEW_DIRECTORY`.

| Stage | Goal | Change | Check | Remaining issue |
|---|---|---|---|---|
| V0 | Confirm metal frequencies survive attack overlap and identify clipping risk | Isolated five-mode probe, then three overlapping strikes in floating point | [Raw probe](v0.txt) measured 1.8001 peak before gain and recovered all five expected spectral peaks | No musical phrases or score yet |
| V1 | Play a complete, traceable three-movement canon | Complete prime relabelling orbits, two/three delayed voices, three modal sets, stereo early reflections, tonic coda, annotated rows and sample-addressed strikes | [Five test groups](tests-v1.txt), 217 strikes, 43.246 s. [FFmpeg measurement](loudness.txt) found −16.6 LUFS integrated, 8.7 LU range and −1.3 dBFS true peak | Human score needs a pitch legend and an explicit coda. Isolated voice listening still requires outside editing. |

The file manifest binds the V1 sources, tests, human score, strike ledger and recording. The small source snapshot preserves V1 for the independent reviewer after later changes. All source and score data are original. The references in the README were opened and inspected on 2026-12-01.

## Player verification

The host has ffplay 7.1.5 and SDL2, with no /dev/snd or PulseAudio server available. The binding records the [default device attempt](playback-device.txt). A real-time ffplay run on SDL's disk-monitored audio device then delivered the reference samples in order. An initial run matched markers at 1, 10, 20 and 35 s but closed before its final buffered block drained. The probe appends 0.5 s of digital silence to a temporary transport WAV, plays it, then searches the device callbacks for the entire original unpadded stereo master. [Playback transcript](playback.txt) · [Reproducible probe](playback.py)

The retained MP3 is an ordinary stereo encoding of the WAV for listening. The output path, sample checks, spectral tests and loudness measurement establish digital playback. Acoustic monitoring on physical loudspeakers and a subjective listening panel were unavailable.

## V2 · Independent score review

The batch lead inspected V1 at source SHA-256 bc139be35aa681a1de07fd737524ba1be938660410509c5982518a40e10d7d1f. Bell numbers had no pitch legend, and the two-note tonic coda lacked pitches and times in the human score. A musician had to switch to the event CSV.

The score now gives every bell's scientific pitch and MIDI number, rhythmic weights, pulse duration by row, the gap between rows, and both coda strokes with pitch and exact sample. The ledger cross-check uses an independently written note-name table. [Six test groups passed](tests-v2.txt). [V2 hashes](v2.sha256) bind the correction; the master still matched V1 byte for byte. The remaining limitation was the difficulty of hearing a fast answer by itself.

## V3 · Isolate the answers

The mixer now accumulates each voice with all of its reflections, computes a single safe gain, and optionally writes aligned stereo stems with the master. This lets a listener alternate between the crossing parts at noon and reconstruct the published balance in an editor. Master-only and stem editions both use the same gain calculation. A per-stem overload check prevents integer wraparound if cancellation makes a master peak unusually low. Each edition writes only its active voices.

The supplied FLACs are lossless encodings of the three optional WAV stems from the canonical suite. [Independent file decoding and summation](stems.txt) measured the reconstruction error and actual first nonzero sample in each stem. [Seven test groups](tests-v3.txt) cover different seeds, two- and three-voice editions, shared gain, identical timing and filenames, and onset agreement with the CSV. The canonical master remains byte-identical to V1. [Current version manifest](v3.sha256).

Physical speaker monitoring remains unavailable here. Independent final retest is handled by the batch lead and recorded separately from these author checks.
