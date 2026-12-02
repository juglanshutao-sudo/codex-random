# Stage record

| Stage | Goal and change | Check | Remaining work at handoff |
|---|---|---|---|
| V0 | Isolate the direction of a three-agent rotation. Enumerate all permutations of the three initial singleton bundles. | Only successor rotation turns utilities (2,2,2) into (8,8,8). Run `python3 evidence/v0.py`. [Raw output](evidence/v0.txt). | No allocator or verifier in the risk probe. |
| V1 | Build deterministic sequential allocation, a standalone replay checker, exact valuations and an exercised five-agent fixture. | Eight tests cover 729 exhaustive and 200 seeded instances, a four-way exchange, forged traces, witnesses, fractions and file I/O. [Validation](evidence/v1.txt). | A student currently reads the exchange history in JSON. A proposed V3 adds a narrated replay with per-agent before/after bundle values. |

[evidence/v0.sha256](evidence/v0.sha256) and [evidence/v1.sha256](evidence/v1.sha256) identify the versioned artifacts. Their paths are relative to the project root. Recheck with `sha256sum -c evidence/v1.sha256`.

## V2 · exact arithmetic at the input boundary

Independent reviewer P14 reproduced a Python integer-to-string limit when individually valid rational scores produced a very large denominator. They also found that JSON decimal normalization could hide overlong source tokens. The parser now bounds the original number token before parsing it, and exact totals render via Python's exact integer-to-Decimal conversion. Classroom files and V1 certificates retain their original encoding.

The two [new regressions](tests/test_exact_limits.py) failed first and passed after the change. The 45-good test also parses the long numerator and denominator independently and compares the resulting fraction with the literal item sum. All ten tests passed. See [V2 red](evidence/v2-red.txt) and [V2 verification](evidence/v2.txt). Computing the full exact witness still costs time and space proportional to its actual size.

The [V1 archive](evidence/v1-source.tar.gz) contains the original files and manifests. Extract it into a separate directory to check the historical hashes. V2 is frozen in the equivalent V2 archive.

## V3 · explain each verified exchange

The narration now follows the independent verifier's reconstructed ownership maps. Every gift shows its eligible sources, changed holding and utility. Each rotation shows where each bundle came from and each participant's own improvement. A full run prints the final bundles and exact witness arithmetic. The optional one-based step filter still verifies every comparison before releasing text.

The step-13 test uses a hand-checked whole-bundle transfer and expected utility gain. Additional tests cover source selection, invalid indices and a forged last witness blocking the first step. All thirteen tests and the full example are recorded in [the V3 validation](evidence/v3.txt). The [full human-readable output](examples/expedition.replay.txt) accompanies the JSON certificate. The text report scales with the number of displayed events and ordered agent pairs. Large classroom instances can use the step filter. Historical source archives and the current manifest are indexed by [release checksums](evidence/releases.sha256).
