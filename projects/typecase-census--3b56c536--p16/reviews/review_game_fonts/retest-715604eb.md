# P16 Typecase Census independent final retest

**Verdict — PASS.** TC-1 is closed. Normal publication failures preserve an existing authenticated report and signature. The new priority-order comparison agrees with independently derived per-face coverage, exact cardinality and interrupted-search bounds.

Reviewer `/root/review_game_fonts`, independent of implementation and fixes. Reviewed clean `git archive` of `715604ebd399dfabb9732cadd137c14b8f400fdf`, project tree `c97fa8fb02bfa38440abd11f9ea6a5bcda7c986e`, against the original P16 brief and [V1 findings](report.md). Linux x86-64, Python 3.12.14, fontTools 4.61.1, cryptography 50.0.0 and OpenSSL 3.5.7.

## Publication and signatures

The original failed-export reproducer now leaves the prior signature byte-for-byte intact and its report verifies successfully. I independently created an Ed25519 key with OpenSSL and published a ranked report from physical TTFs. I invoked six unsuccessful exports covering a missing report parent, directory signature destination, input hardlink, report/signature symlink alias, alias through a parent directory, and output colliding with the signing key. Every invocation exited 2. After each attempt I compared both existing files byte for byte and verified the pair with both the product CLI and OpenSSL against externally canonicalized JSON. A successful retry changed both artifacts and authenticated under the same key. A changed comparison count failed replay and authenticated verification. [Original reproducer rerun](retest-715604eb/partial-output.log) · [CLI and OpenSSL output](retest-715604eb/publication-rank.log)

I injected a second-rename failure after the first output was actually installed. The publisher restored the old first output when present and removed the new one when there had been no prior output. The existing signature stayed intact and temporary stage directories were cleaned in both cases. The 15-test project suite additionally passed its concurrent signed-writer test. POSIX cooperating processes are the supported coordination boundary here. A killed process, external writer, or irreversible stdout consumption is documented separately. This review did not simulate a power loss. [Failure injection](retest-715604eb/rollback.log) · [Suite output](retest-715604eb/verify.log)

## Priority-order coverage and exactness

For all 24 orders of four compiled fixtures I independently determined each scalar's earliest provider, first provider among the selected fonts, newly covered scalars, overlaps, cumulative coverage, retained IDs, changes of provider and excess count. Every CLI result matched the independent oracle. Every order retained the exact B,C optimum for the six-letter trap. The extra ranked faces correctly depended on priority order.

I built another eight compiled fonts, independently populated their cmaps, and supplied an order that covers the requested ten scalars with two files. At a three-node budget, the solver disclosed incomplete status, an unproven tie and bounds [2,3] with three selected faces. The priority order retained faces 2 and 4, matching independent exhaustive enumeration. The reported count difference was −1 relative to the incumbent and the excess over the optimum was [0,0]. The offline CLI's separately enumerated optimum agreed, and OpenSSL verified the new ranked evidence. [Bounded report](retest-715604eb/bounded-ranked.json) · [Priority and signature probes](retest-715604eb/publication_rank.py)

I reran the independent raw sfnt format 4/12 reader and union dynamic program on the final source. Real fixture and installed font witnesses, stale file rejection, signed v1 compatibility, supplementary/combining inputs, invalid ranges, lexical ties, and 2,600 seeded differential checks passed. The new comparison answers the Fontconfig reference gap in the original review by showing how a caller's ordered list contributes coverage for the current repertoire. All guarantees remain limited to the documented scalar/cmap model. [Final independent oracle output](retest-715604eb/oracle.log)

From the archived project root, set `REVIEW` to the directory containing this report and run

```sh
python -B verify.py
python -Bu "$REVIEW/partial_output.py"
python -Bu "$REVIEW/retest-715604eb/publication_rank.py"
python -Bu "$REVIEW/retest-715604eb/rollback.py"
python -Bu "$REVIEW/retest-715604eb/oracle.py"
```
