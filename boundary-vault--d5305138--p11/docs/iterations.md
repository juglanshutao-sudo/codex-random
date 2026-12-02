# Iteration record

## V0 — core feasibility, completed

**Goal:** prove buffer-independent FastCDC framing and a real immutable snapshot
round-trip before extending the project. Design, publication invariants and test
specification were written first. `evidence/v0-red.txt` records two expected
failures because no implementation/native executable existed; it is not presented
as discovery of a pre-existing algorithm defect.

**Change:** implemented C++20 streaming FastCDC/Gear/fixed processor, Python frame
consumer, descriptor-anchored store, source capture and staged restore.

**Verification:** `python3 -m unittest discover -s tests -p test_v0.py -v` passed
2 tests. A 131195-byte zero stream produced [65536,65536,123] at five input buffers;
the real CLI reopened, reused all unchanged objects and restored exact bytes and
an empty directory. Output: `evidence/v0-green.txt`.

**Remaining:** independent oracle, malicious metadata, source mutation, real
publication interruption, workload comparison and standalone packaging.

## V1 — complete usable system, implemented pending independent review

**Goal/change:** complete init/snapshot/list/diff/verify/restore/inspect/build;
strict schemas and UTF-8 paths, ordinary-file-only capture, whole-file reassembly
digest, Linux no-replace restore, corruption localization, accounting and user
documentation. Added independent polynomial oracle and frozen known-answer.
The comparison includes real storage for fixed/Gear/FastCDC rather than simulated
deduplication statistics. Added source archive and platform wheel build/install.

**Verification:** 18 unittest cases passed, including six actual process-exit
boundaries, disk bit-flip, valid-hash malicious tree paths, rejected symlink/FIFO,
lock conflict, concurrent source writes, metadata and hardlink policy. Separate
`scripts/failure_probes.py` records six reopening/recovery checks and one disk
corruption experiment. `scripts/demo.py` restored all 36 versions byte-identically.
`scripts/package_check.py` built the source archive into a wheel and exercised the
installed executable in a clean venv outside the source cwd. Generated comparison
and boundary plots were opened and inspected by the owner; they are not screenshots
or independent visual approval.

**Self-found boundary fix:** an empty source directory initially bypassed invalid
read-buffer validation because the check lived only inside the file chunker.
The real CLI regression first failed (`evidence/v1-empty-input-red.txt`); validation
now runs at capture entry as well. This is a V1 implementation correction, not an
independent V2 review claim.

**Observed comparison:** raw/CSV histories benefit greatly from CDC, while these
PNG/ZIP rewrites show much smaller reuse. Gear slightly reduces total stored raw
history bytes more than normalized FastCDC in this small fixture; this mixed
result is retained. Timing is one local run and is not a speed ranking claim.

**Remaining:** V2 independent review and actual fixes/recheck. All six hard exits
left one hidden temporary file; some pre-snapshot exits also leave unreachable
objects/trees. This directly motivates a useful V3 cleanup capability.

## V2 — P11-SYS-001 corrected, pending independent recheck

Independent systems review returned `changes_required` for one Important finding:
`verify` checked directory prefixes but omitted a file entry's full relative path.
The canonical, valid-hash/count probe accepted a 4097-byte file path while restore
rejected it. The original review and evidence in `docs/reviews/` remain untouched.
The defect is corrected, not reclassified as a limitation.

**Change:** one shared UTF-8 byte-length validator now checks every full file and
directory entry in both verification and tree loading. Over-limit entries produce
an integrity issue and are not counted as verified files. No format change.

**Red/green evidence:** a byte-identical copy of the independent original probe
was run before the change (`evidence/v2/original-probe-before.json`: verify 0,
restore 3). Independent canonical/hashlib fixtures exercise files/directories,
4096/4097 bytes and ASCII/multibyte UTF-8: eight combinations including descriptor
walking of accepted restores and unchanged pre-existing targets. The initial
regression failed on the two 4097-byte file variants; its output remains in
`evidence/v2/path-boundary-red.txt`. After correction, the original probe records
verify 3 / restore 3 / no target in `original-probe-after.json`. Its final assertion
expects the old bug and therefore exits 1; this is explicitly documented in the
adjacent run record rather than reported as a passing legacy test. The full V2
suite passed 19 tests (`evidence/v2/tests-green.txt`).

Root was notified of the stable source checkpoint before V3. Independent recheck
of the changed source remains pending; this entry is the author's fix account.

## V3 — explicit residual cleanup implemented, pending independent recheck

**Observed need:** all six V1 publication interruptions left a temporary file and
some also left unreachable objects/trees. The new `recover REPO` defaults to a
read-only plan. `--apply` recomputes and applies it under an exclusive flock;
optional `--expect-plan TOKEN` rejects changed state. Published snapshot manifests
are never deleted. Full published graph/file verification precedes reachability.
All recognized objects and trees are independently checked for their local
hash/schema validity; unknown names, corrupted files, links or special types
block deletion. Temporary files must match the strict generated naming convention
and be bounded regular files. Empty shard directories remain.

**Mutation boundary:** the inventory binds content hashes, file identities and
directory anchors. Apply rescans before the first deletion, then checks each
candidate and parent immediately before descriptor-relative unlink and fsync.
Observed replacements stop cleanup, including substitutions injected after the
first successful deletion. Cooperative flock is required; this is not a defense
against malicious same-UID changes in the final check/unlink instruction window.
Removed candidates need no rollback: rerunning derives remaining reachability.
Hard-linked temporary aliases of retained files count as zero reclaimable inode
bytes, separate from removed pathname lengths.

**Implementation/verification:** the absent-command failure was recorded first
in `evidence/v3/recovery-red.txt`. Twelve recovery test methods now cover all six
capture interruption residues, live and orphan corruption, false file hashes,
over-limit UTF-8 paths, no snapshots, locks, stale plans, candidate/shard/lock
replacement, links/FIFO/unknown entries, and three cleanup interruption points.
The full suite passed 31 tests (`evidence/v3/all-tests.txt`).

`scripts/recovery_probes.py` separately issued 148 actual CLI processes: six
capture residue cases and three cleanup crashes plus locks, promoted references,
corruption and a symlink guard. It independently compared names/types/content
before and after dry-run. Its 31 retained-snapshot restore comparisons all matched
bytes, including empty directories; completed cleanup reruns removed zero items.
Candidate counts in the six fresh cases were 1, 2, 19, 20, 25, 1; each was removed.
The published-snapshot temporary hard link had 462 namespace bytes but zero
estimated reclaimable file bytes. Cleanup exits before deletion / after unlink /
after fsync left respectively 20 / 19 / 19 of 20 candidates; fresh plans finished
cleanup while every retained snapshot still verified and restored.

**Packaging:** version raised to 1.1.0 with compatible repository format 1. The
package check now builds from a source archive, installs the platform wheel into
a clean venv, and exercises installed `recover` through real interruption,
dry-run/apply/repeat and post-cleanup verify/restore outside the source cwd.
Final execution evidence is `evidence/v3/package-check.json`; V1 artifacts and
their evidence are preserved under their original paths.

**Remaining:** root-assigned independent V2/V3 recheck. No automatic retention,
lost-snapshot reconstruction, corruption repair, arbitrary external staging
cleanup, physical power-cut simulation, or hostile concurrent-writer guarantee.
Unknown/corrupt residue intentionally blocks apply; this is an explicit cleanup
contract, not a claim that the repository has become a secure backup system.
