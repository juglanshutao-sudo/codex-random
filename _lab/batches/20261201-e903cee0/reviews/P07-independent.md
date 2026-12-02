# Cue Loom independent CLI review

Reviewer P13, V1 commit 649667370e85. Verified the working project matched that commit with a path-scoped git diff and ran a private copy. Read the CLI, parser, time map, overlap sweep, staging code and README.

## Observed workflow

Eight project tests passed. Exporting the rough cut and reopening it with FFprobe produced (start, duration) in milliseconds of (200,720), (1900,1000), (2600,108), (3501,299), (4300,600). I independently calculated the piecewise fractions using the example's 2100/1500 and 1200/2000 slopes with unit tails. All ten exact audit endpoints matched. The compressed example returned 3 and created no output. Swapping the order of two CSV source coordinates returned 2 with an anchor-3 location. The no-overwrite and byte-preserving publishing behavior held in the project tests.

## Finding

A damaged text payload can pass validation and reopen in Cue Loom while losing an entire subtitle in a downstream reader. I made a UTF-8 source with one cue from 1s to 2s and payload bytes `left\x00right` (actual embedded zero), then ran the standard export with claps.csv. Cue Loom returned 0, status exported, one cue, zero diagnostics. FFprobe detected the subrip stream but returned zero packets with either auto-detection or forced SRT. The parser currently accepts NUL as nonblank caption text. P07 owner should reject an embedded zero before mapping, report its position, and test the no-output and retry paths. Preserve normal payload bytes and line endings. Recheck a cleaned equivalent through FFprobe. Independent repair verification is pending.
