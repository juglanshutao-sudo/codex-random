# TimGM6mb flute sample

flute-g6.wav contains the complete unmodified PCM values from FluteG6 in TimGM6mb.sf2, © 2004 Tim Brechbill and © 2010 David Bolton. The SoundFont and the extracted sample are licensed under GPL version 2. The same license applies to the rearranged and crossfaded demo WAVs in evidence/. The packaged license is [COPYING-SAMPLE](COPYING-SAMPLE). On 2026-12-01 UTC, the WaveCue project extracted the PCM as a WAV and produced these edited recordings:

- [Original loop export](../evidence/flute-loop-v1/loop.wav) and [revised loop export](../evidence/flute-loop/loop.wav) trim the source and apply cyclic overlap at the seam.
- [Audition](../evidence/audition.wav) repeats the revised loop eight times.

The complete source excerpt is [flute-g6.wav](flute-g6.wav). The extraction script below and the [cut and audition commands](../README.md) reproduce the audio. This project is independent of the SoundFont authors.

Source distribution [Debian timgm6mb-soundfont](https://packages.debian.org/stable/timgm6mb-soundfont), [upstream MuseScore source](https://github.com/musescore/musescore-old/commit/90c33ef9d87b3f5ff92efd3b07d89eb455fb1fef). The packaged SF2 has SHA-256 c5378b62028c920cb11e4803327983fee2f2cdff5dc89c708e39da417e51c854. Its first sample has 9320 frames at 22500 Hz and SoundFont loop endpoints 3924 and 7954. These existing markers provide a musical neighborhood for comparison. The chosen cut need not recover the author's markers.

```sh
python examples/extract_flute.py /usr/share/sounds/sf2/TimGM6mb.sf2 /tmp/flute.wav
sha256sum /tmp/flute.wav
```

The reproduced mono PCM WAV digest is 286c12164a8bf4baa093a93f70f15fe272e6ff9db6cb11657321da470c800c57.
