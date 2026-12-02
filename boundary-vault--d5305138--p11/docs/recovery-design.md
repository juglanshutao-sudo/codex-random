# V2 path correction and V3 recovery design

Execution is authorized by the root agent for the existing P11 project. Review
reports and V1 evidence remain immutable. This document is an owner design, not
an independent review result.

## V2: P11-SYS-001

The independent probe is reproduced before correction with a byte-identical copy
under `evidence/v2/`; the original review directory is not written. A shared
UTF-8 byte-length validator enforces the 4096-byte relative-path limit in both
`load_tree` and `verify`, including every file leaf and directory entry. Invalid
entries produce an integrity issue and are never counted as verified files.
Independent canonical/hashlib fixtures cover 4096 and 4097 bytes, files and
directories, ASCII and multibyte names, and unchanged existing restore targets.

## V3: explicit residue recovery

`recover REPO` is a dry-run. `recover REPO --apply` acquires the repository's
exclusive flock and recomputes current state before any deletion. An optional
`--expect-plan SHA256` requires the exact previously reported namespace/graph
state. Neither command deletes a published snapshot or changes repository format.
No retention policy is introduced.

### Plan and preconditions

1. Anchor root, lock, objects, trees and snapshots to directory/file descriptors.
   Refuse symlinks, special files, unexpected names, wrong shard prefixes and
   replacement of those anchors. Object shards are traversed with O_NOFOLLOW.
2. Inventory all recognized regular files with identity, bounded length and raw
   SHA-256. Validate ordinary object headers/plaintext hashes and tree/snapshot
   canonical schemas. Recognized `.tmp-<32 lowercase hex>` files may be partial,
   but are bounded, regular, and never reachable by the snapshot format.
3. Fully verify every published snapshot, including reconstruction hashes and
   path/count constraints. Walk those roots to collect all reachable tree and
   object IDs. If any graph or namespace is malformed, report blockers and permit
   no cleanup. Do not call unclassified data an orphan when root validation fails.
4. Candidates are validated objects/trees outside the reachable sets, plus the
   recognized temporary files. Include exact paths, file lengths and classes in
   the dry-run. The plan token binds configuration, all namespace entries and
   identities, directory anchors and the snapshot root set.

### Applying and interruption semantics

Apply requires an exclusive `Repository` handle. Before any unlink, rescan the
namespace, compare the complete plan token and recheck the anchors. Before each
unlink, reopen the parent by a validated descriptor, verify the parent identity,
and recheck the candidate's regular-file identity and raw content digest. Never
follow a candidate symlink or recursively remove directories. Empty object shard
directories are retained. Each completed unlink is followed by parent-directory
fsync. Failure stops further cleanup; already removed unreferenced entries do not
need rollback. A fresh command derives the remaining candidates from current state.

Temporary files may be hard links to published objects or metadata after an
interruption. Removing such an alias must not be reported as reclaiming its full
file length. Report unlinked namespace bytes separately from estimated reclaimable
inode bytes, grouping by device/inode and link counts. No total device free-space
claim includes directory or journal allocation.

Fault probes will exit before cleanup, after unlink but before directory fsync,
and after fsync. All retained snapshots must still verify and restore in new
processes. A repeated successful apply must remove zero entries. Partial cleanup
is deliberately resumable, not an all-or-nothing garbage-collection transaction.

### Concurrency and limits

The supported mutation model is this tool's cooperative flock protocol on a
trusted local filesystem. Descriptor anchoring, no-follow opens, complete-plan
revalidation and per-entry checks reject observed namespace replacement and
prevent following a symlink outside the repository. They are not a claim of
protection against a malicious same-UID process modifying files in the last
instruction window; POSIX pathname unlink is not a conditional inode deletion.
The tool remains unencrypted and unauthenticated. This existing trust boundary
is stated explicitly, not hidden behind a safe-backup label.

Unreadable/corrupt orphan files and unknown namespace entries are retained and
block apply rather than being guessed away. Recovery does not reconstruct lost
snapshots, repair corrupt data, remove arbitrary restore/init staging directories,
or delete published snapshots. These are deliberate precise cleanup boundaries.

## Tests and evidence before delivery

- Actual residual data from all six existing capture-crash boundaries.
- Dry-run content/namespace unchanged; every proposed deletion absent from live
  reachability; hard-linked temporary alias of a live object preserves that object.
- Apply then verify and byte-identical restore of all retained snapshots; apply
  again yields zero deletions; partial pre-first-snapshot repositories recover.
- Published corrupt chunk/tree/snapshot, false file digest and P11-SYS-001 input:
  fail closed with no deletions.
- Symlink object/shard, FIFO, unknown entry, changed candidate, replaced shard or
  lock, and newly published roots invalidate a plan before deletion.
- Shared/exclusive lock conflicts return busy; genuine cleanup process exits
  preserve all roots and allow a fresh plan/resume.
- Build upgraded source/wheel artifacts, isolate installation and exercise the
  new default dry-run/apply commands through the installed console executable.
