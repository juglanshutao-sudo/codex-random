# P10 release recheck

Reviewer `/root/p16`; frozen release `9502f3c7` at `/tmp/final-review/P10`. Linux, Python 3.12.14, NumPy 2.3.5. Release digest-list SHA-256 `8a871f9d757b331842a2765f6a5d727953cbc5f319c014322d7e296a3f632daa`; organ.py `876cfe248710`, engine.py `2846e0b4f046`. All release hash entries and all six tests passed. All newly created assets were outside the frozen project.

## Reproduction

Executed from the frozen release with `PYTHONDONTWRITEBYTECODE=1` and `d=/tmp/p16/final`:

```sh
sha256sum -c evidence/v3.sha256
python -m unittest -v tests
python organ.py render examples/folding-light.breath "$d/original"
cp examples/folding-light.breath "$d/edited.breath"
echo 'pump 18 .7 1' >> "$d/edited.breath"
python organ.py render "$d/edited.breath" "$d/edited"
for t in original edited; do
  python organ.py clip "$d/$t" unpowered "$d/$t.wav"
  python studies/readback.py "$d/$t"
done
python organ.py render examples/valve-study.breath "$d/reservoir"
python organ.py render examples/valve-direct.breath "$d/direct"
python studies/compare_routes.py "$d/reservoir" "$d/direct"
for t in original edited reservoir direct; do
  inkscape "$d/$t/registration.svg" -o "$d/$t.png" -w 704
done
```

**V1 stale-PCM finding closed.** Copied the freshly rendered original take, zeroed the same 100 PCM frames [270000,270100) as the V1 counterexample using Python wave, kept rate, format and frame count unchanged and invoked `organ.py clip altered unpowered rejected.wav`. Exit 2, checksum mismatch with a fresh-render remedy, destination absent. Then replaced the copied WAV with the same-length edited take and asked for the *unaffected intake cue*. Exit 2, same clear message, destination absent. Valid original and edited cue exports each matched the [261818,392727) samples of their respective full performances byte-for-byte.

**V1 introductory edit finding closed.** The revised stroke changes 23,033 samples in the unpowered cue, raises RMS from −15.87 to −13.59 dBFS and restores 0.960 s in the middle of the held chord. The edited roll shows the pressure swell centered in the beat-18-to-19 region and a matching gap between its red spans. The original WAV retains SHA-256 `604cf7b5a0e0…`, matching both the release and frozen V1.

**Expression comparison verified.** A plain diff of the two Hinge scores produced a single changed route header. Each 192,000-frame take received 2.22 units. The reservoir take spent 2.22, spilled 0 and was unpowered for 1.063333 s under held keys. Direct feed spent 0.924935916, vented 1.295064084 and was unpowered for 4.566667 s under held keys. Maximum ledger residual was ~1e-9. Both rasterized rolls share the note and stroke placements, while direct feed has discrete pulses and longer red intervals after strokes. The existing Chromium playback evidence records natural completion and nonzero analyzer levels on all three release WAVs. This reviewer inspected PCM, ledger and raster maps. Physical listening and historical-instrument calibration remain unmeasured, as documented.

**Decision: pass.** Both requested changes hold on their original failure cases, the default performance is preserved, and the new whole-score expression comparison is reproducible.
