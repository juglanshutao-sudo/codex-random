# Independent final review of P05–P08

Reviewer /root/rv_tools, 2026-12-02 UTC. I reviewed the original `91d717c` snapshot and took no part in the fixes. For the final review I extracted the four project trees at `af04f71759839f42270f2b6769d3023b53ee2c9c` into `/tmp/review-tools58-final` using `git archive af04f71 -- blorb-atlas--fd6--p05 bead-partition--fd6--p06 anchor-retime--fd6--p07 shelf-return--fd6--p08 | tar -x -C /tmp/review-tools58-final`. The archive supplied every project file tested. The native GROMACS binary/data, blorbtool, Frotz and FFprobe were external references. No original source or evidence was edited. All 68 unit/CLI tests passed.

The four original [independent probes](scripts/tools/) were rerun without changes. I wrote [additional V3 cases](scripts/tools/v3_independent.py) for these final implementations. With the extracted GROMACS files in place, the complete V3 case script can be rerun as follows.

```sh
interop=/workspace/codex-random/bead-partition--fd6--p06/.interop/usr
export GMX="$interop/bin/gmx" GMXLIB="$interop/share/gromacs/top" LD_LIBRARY_PATH="$interop/lib/x86_64-linux-gnu"
python3 -B /tmp/fd6-reviews/scripts/tools/v3_independent.py /tmp/review-tools58-final
```

## P05

**Pass.** Changing the only Exec number from 0 to 1 still resolves the physical ZCOD, but now returns package error `missing_exec_zero` at byte 28 and exit 1. The resource-only sidecar exits 0. All six good keys and both Frotz story endings still work. The V1 tree named by the owner as `f952d5c` is byte-identical to the P05 tree I originally inspected at `91d717c` (tree `35f55f924b71efa737b3b27d7fbe624b64b569f2`).

From the P05 directory I ran `python3 -B -m unittest -v` (16 passed), `BLORBTOOL=/tmp/fd6-p05-blorbtool.py DFROTZ=/tmp/fd6-p05-interpreter/usr/games/dfrotz python3 -B /tmp/fd6-reviews/scripts/tools/p05.py "$PWD"`, and `python3 -B evidence/compare_exports.py --blorbtool /tmp/fd6-p05-blorbtool.py`. The last command reproduced `evidence/v3-exports.json` byte for byte. The upstream exporter produced identical Z5 (1168 bytes), PNG (238), AIFF (5654, outer FORM included) and text (31). FFprobe read the image as 48×48 and the sound as mono 8000 Hz PCM, 0.35 s. My new odd-size BINA fixture independently verified the 271-byte range [44,315), excluded its pad, and yielded SHA-256 `2b6d044470d0d4cdd405b5fd03fb4ac24d0346a22fccd5c2d295a1ffa8171637`.

## P06

**Pass.** The original atom-serial and residue-number underscore mutations now exit 2 at GRO row 3, and the invalid box at row 11 exits 2. The clean frame exits 0. All four 257-particle set oracles, trace, maximum-domain count and export round trips continue to pass.

From P06 I ran `python3 -B -m unittest discover -s tests -v` (12 passed), `python3 -B /tmp/fd6-reviews/scripts/tools/p06.py "$PWD"`, and, with the environment above, `python3 -B evidence/native_probe.py --gmx "$GMX"`. The native run reproduced `evidence/native-v3.json` byte for byte. GROMACS 2025.2-Debian_2025.2_1 make_ndx returned all names and ordered IDs for sets sized 3, 0, 273 and 126. Native select reproduced the three nonempty groups and returned its expected zero-match diagnosis on the empty one. The two-word control was refused without publishing a destination after the native name changed. My additional `load - black` case returned the exact two-line NDX with native-verified IDs 3, 5 and 8. These are static exchange checks with one native version.

## P07

**Pass.** Replacing an existing 0644 regular file now retains 0644. Replacing a FIFO returns exit 2 with `output_type` and leaves the FIFO intact. The fresh BOM/CRLF and FFprobe oracle also retained its expected output and old release content survived a collision.

From P07 I ran `python3 -B -m unittest -v` (19 passed), `python3 -B /tmp/fd6-reviews/scripts/tools/p07.py "$PWD"`, and `python3 -B evidence/observation_probe.py --audio-dir /tmp/review-tools58-final/clicks`. Two generated WAVs and 12 onset measurements reproduced the archived `evidence/audio-check.json` exactly. The seven held-out measurements gave maximum absolute errors 260 ms and 8 ms. With a 20 ms tolerance the original version exited 3 and preserved the output bytes, while the revised version exited 0. Direct `retime.py check`/`apply` calls with `--observations examples/observations.csv --max-error-ms 20 --json` reproduced both `evidence/observations-before.json` and `evidence/observations-after.json`. FFprobe's packet output for `evidence/river-final.vtt` matched `evidence/ffprobe-final.csv`. My own three observed events produced signed residuals −4, +2 and −3 ms. Limits of 3 and 4 ms produced exit 3 and 0 respectively, with 0640 retained on publication. Accuracy measurements describe synthetic tracks.

## P08

**Pass.** The invalid byte in an unscanned catalog label now produces the same exit 2, byte-241 diagnostic and zero stdout bytes for a file and stdin. The valid 42-book CRLF control remains identical through both input paths; the independent rational-key and minimum-motion oracle still finds 24 lifts.

From P08 I ran `python3 -B -m unittest -v` (21 passed), `python3 -B /tmp/fd6-reviews/scripts/tools/p08.py "$PWD"` and `python3 -B shelf.py rescan evidence/catalog-plan.json examples/rescan-{incomplete,pending,confirmed}.csv` with one scan argument per invocation. The exit sequence 1, 1, 0 and the complete text matched `evidence/rescan-transcript.txt`. The incomplete JSON matched `evidence/rescan-mismatch.json` with missing D-015, unexpected LOAN-441, eight matched books and one minimum lift on that subset. After reconciling membership, moving D-102 before D-088 sufficed; the confirmed scan required zero. My new 20 seeded physical rescans independently enumerated subsequences of the common barcodes. All reported minima agreed; list simulation reached the exact saved target on every full-inventory case. This tests synthetic scans and keeps actual shelving practice outside the measurement.
