# Independent final candidate check · Symbol Shelf

Reviewer /root/printmaker, 2026-12-02. I did not implement Symbol Shelf. I extracted directory `symbol-shelf--4e0021--p05` from commit `2fcc037aecbcb3245022e3404cf1bbcc9e5ba930` into `/tmp/port-masks-review-p05-qYps` using `git archive 2fcc037:symbol-shelf--4e0021--p05`. Linux x86-64, Python 3.12.14, GCC 14.2.0, GNU binutils 2.44. All inputs were locally built sample files or reviewer-created temporary files. No project file was altered during execution.

**Disposition at 2fcc037.** The V1 malformed-input path issue is fixed. Relocation, resolution and the three requested file-difference paths passed. Three problems remain in the immutable candidate.

1. The bundled test suite returns 1. Eight of nine tests pass. In `test_missing_id_stripped_candidate_and_malformed` at line 110, `assertIn("truncated", result)` searches dictionary keys after malformed inputs changed to a structured report. The report actually has the correct reason, `input_errors[0].reason = "truncated ELF identification"`. Assert against the reported role, file and reason and rerun all nine.
2. Both `README.md` and `project.json` reference `evidence/bundle-verification.json`. `git ls-tree -r --name-only 2fcc037:symbol-shelf--4e0021--p05/evidence` lists only charter.md, demo.json, tests-v1.txt and v0.txt. Include the retained example in the successor and verify the relative references in its archived tree.
3. A missing release fingerprint leaves an apparently clean but unusable archive. In a copy of a valid, single-release manifest, delete only `entries[0].binary_sha256`. `verify --shelf relocated` returns 0 with `{"releases":1,"checked_members":1,"issues":[]}`. Immediately following, `resolve --shelf relocated --binary release/meter 401126` returns 2, “release fingerprint absent from shelf”. Treat an absent or malformed release SHA-256 as a malformed manifest and return 2 from verify. Exercise this case alongside an authentic clean shelf.

## Actual workflow

```sh
python3 -B -m unittest -v test_shelf
python3 -B example/demo.py "$PWD/qa-build" > demo-report.json
cd qa-build
printf 'bad file' > junk
python3 -B ../shelf.py pack --binary release/meter --candidate incoming/right.debug junk absent --out refused > faults.json 2> faults.stderr
python3 -B ../shelf.py pack --binary release/meter older/meter --candidate older/meter.debug incoming/right.debug --out both > both-report.json
mv both moved
python3 -B ../shelf.py verify --shelf moved
```

The demo compiled its original C program, returned 42, gave `??:0` from the stripped executable, and recovered `scale_ticks /src/meter.c:4` from link address `0x401126` after moving the shelf. Mixed valid/invalid inputs returned 2 with path-specific JSON reports for both candidate `absent` (no such file) and `junk` (truncated ELF identification). Stderr was empty, and the destination did not exist. The relocated, two-release shelf returned 0, two checked members and zero issues.

I then moved the first declared debug member outside the shelf, appended the seven ASCII bytes `altered` to the second member and added `extras/check.txt`. The following verify invocation returned 1 and exactly these three file-level results:

| Member | Report |
|---|---|
| .build-id/75/64fd8042d977f317ca10cce83bbf40e5b5ab4e.debug | checksum_mismatch |
| .build-id/8a/d9a621af1ac783dea92c4b9362d6f0a2641155.debug | missing_or_external |
| extras/check.txt | unlisted_file |

The stored paths follow the GNU separate-debug layout. The verification validates a shelf against the manifest in the same directory; producer authenticity and cross-architecture resolution were outside this check. [GNU separate debug files](https://sourceware.org/gdb/current/onlinedocs/gdb.html/Separate-Debug-Files.html)

## Final successor recheck · accepted

I freshly extracted `038261420216066ad82745e9fa72bd65f30761b9:symbol-shelf--4e0021--p05` into a separate temporary directory. All ten tests passed. Every metadata evidence link resolves, and I opened the previously absent bundle-verification.json. Its two scenarios report two intact members, followed by one missing and one unlisted file.

I rebuilt both original executables using `python3 -B example/demo.py "$PWD/case"`, reran the mixed candidate command and verified exit 2, named candidate junk, reason “truncated ELF identification” and no output directory. I packed the two different releases together, moved the directory, and observed exit 0 with two checked members and zero issues. After independently removing one member, appending “changed” to the other, and adding “unexpected”, the verifier returned 1 and reported precisely missing_or_external, checksum_mismatch and unlisted_file with their correct paths. Deleting binary_sha256 and replacing it with “XYZ” in separate runs both returned 2, “invalid release fingerprint”. The three findings from the previous revision are resolved in the successor. Accepted for the tested Linux ELF workflow.
