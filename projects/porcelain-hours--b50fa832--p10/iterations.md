# Rehearsal ledger

## V0 · Six seats at full density

The test was whether independent ringing voices could occupy different stereo seats through a 45-second passage without a clipped master. The small study in `evidence/spike.py` uses a repeated six-seat figure, four modal partials per seat, seeded mallet strength and onset spread. It renders in memory at 24 kHz. Run `python evidence/spike.py` to reproduce the three floating-point hashes and one-second envelopes in [the raw observations](evidence/v0.json).

Four-times oversampled peaks measured +7.088 dBFS for 73, +6.589 for 811, and +6.100 for 2601. This version failed the target of −1 dBTP or lower. The shared partial recipe also gave the seats the same material identity when transposed. A gain budget, a distinct recipe per vessel, and room for the final ring therefore became part of the full rendering design. Musical intelligibility was still unknown.

## V1 · Edition 811

The complete 4:04 score adds a withheld fifth note, eight harmonically directed turns and a transposed return for solo Cobalt. The six modal designs, seat positions, three interacting rhythmic groups, separate room bus and performance-wide gain were composed together. The compact edition is the complete 244 seconds. The 70,272,044-byte stereo PCM master is reproducible from the issued 220-strike score.

The seeded render and a separate render from published CSV had PCM SHA-256 `1515453940331b149e1df4dc1e7e33df0811d8e3634f0763b1542bd4a844f8aa`. Onsets, attack types and velocities vary by seed. Over 2:00–2:45 the average absolute change in one-second RMS level was 1.7653 dB for seed 73 and 1.8653 dB for seed 2601 against 811. All three peaks measured −1.8 dBTP. The opening, wheel and return had 35, 159 and 26 strikes and RMS levels of −25.87, −19.42 and −26.04 dBFS. The last 0.67 seconds were digital silence after the decay. FFmpeg's EBU meter returned −17.9 LUFS integrated and an 11.0 LU loudness range.

FFplay routed the complete shipped Opus into SDL's file-backed audio device. The 11,712,000 decoded stereo frames were byte-identical to the captured player output after its initial 2,048 and final 512 silent frames. This is playback-path and signal evidence. The five-listener threshold proposed at discovery remains unmeasured. A listener can test the return by hearing the full work once before reading the cue table.

Environment: Linux x86-64, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, FFmpeg/FFplay 7.1.5. [Signal audit](evidence/performance.json) · [unit output](evidence/tests.txt) · [SDL output](evidence/playback.log). The complete reproduction command is `sh verify.sh /tmp/porcelain-verification`.

## V2 · Protect the score and issue the selected master

The [V1 reviewer](reviews/acceptance.md) demonstrated that rendering onto a hard link erased a two-row input score. Rendering now compares file identity before synthesis. CSV, PCM and restoration writes are staged on the destination filesystem, then published by replacement. A write failure leaves the prior destination available. The published FLAC and a standard-library restoration CLI give listeners the selected lossless recording without a rendering environment.

Replaying the reviewer's command against the two linked names now exits 2. The score's SHA-256 remains `ff9c650ad7cbd91cd756e8afd2ca2c896c9fa7a8cafa0356e032327abf9c3964` and both names still identify the score. Fault-injected PCM writing preserved the previous destination and cleaned the temporary file. The FLAC contains 11,712,000 frames of 48 kHz stereo PCM24. The restored 70,272,044-byte WAV matched the full score rendering, headers included, at SHA-256 `ab74efd9d12f5796fdbb4afaf6ff884a40db8b72c4578fbfd9248b00ed1c4a66`. A separate regression now supplies a decodable but different FLAC and confirms checksum failure preserves an existing WAV. [Hard-link CLI reproduction](evidence/v2-hardlink-cli.txt) · [V2 tests](evidence/v2-tests.txt) · [archival checksums](evidence/lossless.txt)

## V3 · Follow an attack or listen blind

The audio clock now drives an offline score follower for the complete 220-strike edition. The view keeps recent and upcoming notes around the latest attack. Each row identifies the sounding pitch, vessel, touch and phrase. Three movement starts and the two closing landmarks can be selected while paused or playing. The final answer runs G3–D4–B♭3–A3–G3 at 3:40, 3:42.25, 3:43, 3:46 and 3:49. Its held fifth note completes the opening's four-attack gesture. The page reads the issued CSV through its generated companion data, which the tests regenerate and compare.

The [blind protocol](study/facilitator.md) gives the facilitator a neutral full-length handout, an individual free-response prompt and a scoring rule for five first hearings. FFmpeg stripped the title and album from the independently prepared Opus handout. Its entire decoded PCM matched the distributed Opus. **Zero of five listeners have participated.** The discovery threshold of three listeners recognizing the return remains unmeasured.

Ten tests passed. A new four-master run verified bit-exact FLAC restoration, three distinct seed hashes, −1.8 dBTP peaks and FFplay playback of all 11,712,000 stereo frames through SDL's disk output. The software playback matched the independent PCM16 decode at SHA-256 `bf7ebe75e4978bc276725873315eb4a43e363bcf15424b3eb514ca96b3af3965`. The score follower was exercised in headless Chromium on localhost at a 390-pixel viewport. The check selected four passages and played through the opening Moon D4 attack, checking the highlighted row against the published score. [Full audio verification](evidence/v3-full-verification.txt) · [browser playback](evidence/v3-browser.txt) · [test results](evidence/v3-tests.txt)
