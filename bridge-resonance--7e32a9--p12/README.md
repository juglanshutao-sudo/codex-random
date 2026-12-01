# Bridge Resonance · 余弦琴桥

Pluck either of two digital strings and hear their shared bridge transfer energy. Edit a short phrase, audition it, and take the sound away as 48 kHz stereo PCM.

## Run

Open `index.html` in a browser. If the browser blocks local HTML, serve this directory with `python3 -m http.server 3000 --bind 127.0.0.1` and visit http://127.0.0.1:3000/. The runtime uses plain JavaScript and Web Audio with no package install, external assets or network requests.

Use **Pluck string A** to hear an isolated pluck. **Replay A disconnected** repeats the same pluck without transfer. The button follows the last plucked string. The waveform title and time axis follow the sounding signal, and the phrase display returns when playback stops or completes. **Play phrase** auditions the editable score. Onsets are in seconds, strengths run from 0.05 to 1, and A and B appear as the left and right audio channels. **Save phrase** creates a JSON document that **Open phrase** reads back. **Export WAV** produces a 16-bit interleaved stereo recording of the current score.

[Desktop screenshot](evidence/desktop.png) · [Mobile screenshot](evidence/mobile.png) · [Recorded default phrase](evidence/demo.ogg) · [A coupled](evidence/coupled.ogg) · [A disconnected](evidence/disconnected.ogg)

## Mechanism

Each string carries two circular delay buffers, one in each direction. Their lengths approximate half the uncoupled period. At the common bridge, a two-dimensional rotation with angle `coupling` redistributes arriving waves before reflection. Its norm is unchanged, while the reflection gain is applied at both ends. A triangular, signed initial disturbance launches the pluck in both directions. The audible channels are sampled at the bridge with bounded output shaping, so audible amplitude is not a mechanical energy meter.

Delay is integer-quantized at 48 kHz. This can shift high requested frequencies by a few hertz. Coupled modes need not match the uncoupled pitch labels. The 2.4-second tail is fixed, so long resonances may end while still audible. The rotation is a passive, directional energy exchange model and has not been fit to a measured instrument. There are up to 48 plucks, with onsets from zero to eight seconds.

## References

- Julius O. Smith's **Digital Waveguide Models** describes reduction of waves travelling in opposite directions to two delay lines. The model follows this bidirectional representation and uses its own two-channel scattering step. [Stanford CCRMA](https://ccrma.stanford.edu/~jos/pasp/Digital_Waveguide_Models.html)
- The **Faust Physical Modeling Library** documents strings and bridge terminations. I used it to compare how string and bridge components are factored. This project does not incorporate its code. [Faust physical models](https://faustlibraries.grame.fr/libs/physmodels/)
- The **Web Audio API** describes sample buffers and one-shot buffer source scheduling. The instrument renders the same frames for the audio graph and file encoder. [W3C Web Audio API](https://www.w3.org/TR/webaudio/)

## Verification

`node --test model.test.cjs` tests transfer, invariants, pitch, WAV framing, round-trip determinism and input rejection. `python browser_test.py` uses Playwright and system Chromium. It checks both viewports, measures actual audio signal at a Web Audio analyser connected to the destination, stops playback, edits the phrase, verifies the PCM header and frame count and rejects an invalid project without replacing the open phrase. Audio graph capture verifies the browser playback path. It does not measure physical speakers.

See [design and stage evidence](DESIGN.md), [review](REVIEW.md) and [browser run log](evidence/browser.txt). No audio samples are bundled in the engine. The demo was rendered from the default score and transcoded with FFmpeg.
