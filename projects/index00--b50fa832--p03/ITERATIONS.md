# Iteration record

## V0 — FILE moves before INDEX 01

The spike wrote a single image and two WAVE files containing the same deterministic stereo ramp, with the first five sectors in the left file and a 13-frame non-sector tail on the right. Manually splitting the left file at sector 3 put track 02's INDEX 00 in the previous file while INDEX 01 began at zero in the next. Three decoded spans rebuilt all 5,305 frames. Flipping the low byte of the right channel at local frame 17 was located at disc frame 2,957. Silent stored PCM equals generated zeroes byte for byte. A digest alone loses the distinction. Raw run: `python3 spike/probe.py` in `evidence/v0.txt`.

This first probe used a hand-written span table. V1 must derive endpoints and gap provenance from the sheet, verify exported files and refuse invalid input rather than assigning overlapping or missing samples.

## V1 — portable span ledger and two-sided checks

Added a CUE parser binding FILE at each INDEX, checked RIFF PCM access, a normalized source-and-generated timeline, three lossless gap allocations, manifest-backed export, source verification, source-independent rebuild, and two-layout sample/index/provenance comparison. Input/format restrictions are explicit in the README.

The two-file CLI exercise exported and rebuilt 61,753 frames. FFmpeg independently produced the same PCM SHA-256 as the manifest. FFplay completed the reconstructed WAVE on its headless SDL playback sink. An additional trial converted two real installed speech recordings to 44.1 kHz stereo and recovered 132,772 frames byte-for-byte under separate-gap export. Twelve automated tests passed, including 24 generated partitions. See `evidence/v1-cli.txt`, `v1-real-audio.txt` and `v1-tests.txt`. The product is ready for independent review. This corpus contains a documented real-world layout and separately sourced real sounds, but no paired field delivery from a holding institution.
