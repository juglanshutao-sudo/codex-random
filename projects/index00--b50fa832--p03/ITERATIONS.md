# Iteration record

## V0 — FILE moves before INDEX 01

The spike wrote a single image and two WAVE files containing the same deterministic stereo ramp, with the first five sectors in the left file and a 13-frame non-sector tail on the right. Manually splitting the left file at sector 3 put track 02's INDEX 00 in the previous file while INDEX 01 began at zero in the next. Three decoded spans rebuilt all 5,305 frames. Flipping the low byte of the right channel at local frame 17 was located at disc frame 2,957. Silent stored PCM equals generated zeroes byte for byte. A digest alone loses the distinction. Raw run: `python3 spike/probe.py` in `evidence/v0.txt`.

This first probe used a hand-written span table. V1 must derive endpoints and gap provenance from the sheet, verify exported files and refuse invalid input rather than assigning overlapping or missing samples.

## V1 — portable span ledger and two-sided checks

Added a CUE parser binding FILE at each INDEX, checked RIFF PCM access, a normalized source-and-generated timeline, three lossless gap allocations, manifest-backed export, source verification, source-independent rebuild, and two-layout sample/index/provenance comparison. Input/format restrictions are explicit in the README.

The two-file CLI exercise exported and rebuilt 61,753 frames. FFmpeg independently produced the same PCM SHA-256 as the manifest. FFplay completed the reconstructed WAVE on its headless SDL playback sink. An additional trial converted two real installed speech recordings to 44.1 kHz stereo and recovered 132,772 frames byte-for-byte under separate-gap export. Twelve automated tests passed, including 24 generated partitions. See `evidence/v1-cli.txt`, `v1-real-audio.txt` and `v1-tests.txt`. The product is ready for independent review. This corpus contains a documented real-world layout and separately sourced real sounds, but no paired field delivery from a holding institution.

## V2 — check the package inventory and typed receipt

The independent reviewer reproduced two false acceptances against V1 at commit `3e89b39d0b992afc127fca88d4bf5c617ece8d05`. See `reviews/acceptance.md`. Before editing the implementation, four new CLI-level tests accepted a clean frozen V1 receipt and exposed surplus media, duplicate keys, silently coerced numbers and a decimal output position that reached a file seek. The captured failure run is `evidence/v2-before.txt`.

The receiver now re-derives the unique ledger from declared lengths, indices and synthetic gap lengths. It compares each typed field with the inferred allocation, rejects duplicate object keys, and checks the entire flat delivery inventory. Documented sidecars are supported. Verification and source-free reconstruction both enforce these checks. All 16 tests passed afterward, including the original V1 manifest, a missing or damaged output, and the reviewer's surplus track and boolean track number. Evidence is in `evidence/v2-after.txt`.

## V3 — compare the tracks a recipient can actually play

Two independently valid packages can have identical disc PCM while assigning the same recorded pregap to different playable tracks. The new `compare-deliveries` command first checks each package, then aligns their spans without opening the CUE or the original media. Its interval report includes output filename and frame, track and role, and the source location stated in the receipt. It distinguishes altered samples, differences in the index table or recorded/generated attribution, and a change confined to the playable files. A corrupt package exits before printing a comparison.

The demo's 5,292-frame recorded gap moved from the end of track 01 into a separate pregap file. Further tests compared recorded silence against generated silence at identical PCM, diagnosed a changed final right-channel sample in two valid deliveries, rejected a renamed WAVE and an undeclared subdirectory, and kept reconstructions outside the verified handoff. All 21 tests passed. See [unit results](evidence/v3-tests.txt).

A fresh run on the Freedesktop front-left and front-right recordings created handoffs using previous, next and separate ownership. The test removed the source CUEs and WAVs, rebuilt all three, and compared every sample of each independent FFmpeg decode against the single-image oracle. Each reconstruction contained 132,772 stereo frames with PCM SHA-256 `bc4f10ac6431fa3ffdcc8ac5b557ba893e9bc4ed82e88f8c654d9ca422f7f283`. Comparison traced the 1,764-frame recorded gap at disc frame 63,504 to either track 01 frame 63,504 or pregap 02 frame zero. FFplay completed playback of the next-policy reconstruction on SDL's dummy output. The underlying voice recordings are real; the paired CUE layouts were constructed for this exercise. [Executed handoff trial](evidence/v3-real-deliveries.txt) · [reproduction script](evidence/compare-handoffs.py)
