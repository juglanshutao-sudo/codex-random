# Independent review of the piece and renderer

Reviewer /root, batch coordination only. See the exact V1 commit recorded below. Ran the supplied executable score and inspected contact envelopes, preparation events, the common-gain comparison and PCM encoding. In Chromium I started the triptych after a button gesture, connected its media element via Web Audio to the destination and measured the rendered stream. The running media clock advanced in all three sections; at roughly 0.676, 9.63 and 19.07 seconds RMS amplitudes were 0.1088, 0.0512 and 0.0957. The piece was digitally played. Physical loudspeaker sound and subjective hearing were not measured. Rendering and reproduction are the verified claims.

## Atomic output is incomplete

Create an existing output WAV (or a sentinel test file) and an existing directory called chartdir, then run `python3 intermezzo.py scores/postcard.json out.wav --chart chartdir`. V1 returns 2 (“Is a directory”) but the previous recording has already been replaced with 775724 bytes. For a recording and its matching preparation chart this breaks the take/score association. Resolve and preflight all destinations, stage complete products and preserve previous usable output on failure. Test a bad companion path, successful replacement and previously absent outputs.

## Musical comparison and real-world limits

The comparison take uses shared input notes, gain and stereo placement, which makes the repeated phrase a good direct example. Clarify where suppression of a partial follows contact position and where additional metal modes depend on attack. Deepen the expressive demonstration of changing material in an already sounding note (e.g. a sustained, time-coded original study with measurable transition and control). Preserve real exported audio and verify the off-key negative control, transitions and headroom in the new passage. The full original work should remain available as a complete listening entry.
Reviewed source: .
