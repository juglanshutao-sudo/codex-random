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

## V2 — pending independent review

No author-signed independent review exists. Root assigns a reviewer against a
saved immutable target. Findings, changes and independent recheck go here later.

## V3 — proposed, not implemented yet

Candidate: `recover` performs a strict published-snapshot reachability walk and
reports orphan objects/trees and temporary files; explicit `--apply` removes only
verified unreferenced entries while holding an exclusive lock. It must refuse
cleanup if any live graph is malformed or corrupt, never follow symlinks, survive
interrupted cleanup, and prove every retained snapshot remains byte-identical.
This would address observed interruption residue rather than add cosmetic scope.
