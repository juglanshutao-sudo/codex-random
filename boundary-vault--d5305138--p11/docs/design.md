# Boundary Vault · 内容边界快照 — design frozen before V0

Owner `/root/p11`; batch `20261202-d5305138`; slot P11. This is a local,
unencrypted, content-addressed directory snapshot tool, not a secure backup system.

## Purpose and workflow

An engineer keeps successive versions of raw measurements, CSV exports, source
assets and compressed deliverables. They initialize a repository, snapshot a
quiescent working directory, change it, inspect the diff and physical growth,
verify stored content and restore an earlier version into a new directory.
Restic's documented backup/repeat-backup/restore workflow is direct evidence that
this workflow exists. This project makes chunk boundaries, reuse and failure
behavior inspectable; no market or user-interview claims are made.

## Approaches and decisions

1. Fixed blocks are a useful baseline but lose reuse after insertions.
2. A monolithic Python CDC implementation is easy to inspect but puts every byte
   through Python. It is retained only as an independent mathematical test oracle.
3. **Chosen by the owner under autonomous-development authorization:** a C++20
   streaming chunker and a Python standard-library object store and CLI. The C++
   executable reads an already opened file descriptor and emits bounded binary
   frames. No shell command interpolation and no temporary full-file copy.

## Chunking contract

- Default min/target/max = 2,048/8,192/65,536 bytes. Targets are powers of two;
  normalization level defaults to 2. `fixed`, unnormalized `gear`, and `fastcdc`
  share storage, digest and compression formats.
- Gear is 256 SplitMix64 values, with initial state zero and the standard
  constants 0x9e3779b97f4a7c15, 0xbf58476d1ce4e5b9 and 0x94d049bb133111eb.
  This is our explicitly versioned table, not an interoperability claim.
- Default masks are the paper's MaskS=0x0003590703530000,
  MaskA=0x0000d90303530000, MaskL=0x0000d90003530000. Effective bit counts 11/13/15
  use those masks. Other counts b use positions `16 + floor(34*j/b)`, j=0..b-1;
  this generalization is our profile choice and is described in the format spec.
- The first `min` bytes are skipped. At index `i >= min`, hash the lookahead byte
  `src[i]`, then return `i` on a match: the tested byte belongs to the next chunk.
  This follows Algorithm 1's indexing. Maximum size forces a cut. EOF emits a
  nonempty short tail; an empty file has zero chunks. Read buffer boundaries must
  have no effect. Stream state needs at most one max-sized chunk plus one read
  buffer; no full-file buffering.
- Frame protocol: big-endian uint32 length then exactly that many bytes; zero
  length terminates the stream. Nonzero child exit, missing terminator, invalid
  size or trailing bytes is an error, never a successful snapshot.

## Repository and atomicity

`config.json`, `objects/<2hex>/<sha256>`, `trees/<sha256>.json`,
`snapshots/<sha256>.json`, and `.lock`. Objects are SHA-256 addressed by plaintext,
with a small version/codec/length header and optional zlib level 6 compression
only when it is smaller. Trees and snapshots use canonical UTF-8 JSON, addressed
by their serialized SHA-256. Each directory owns a tree, preserving empty dirs.
Trees contain ordered file chunk references plus whole-file digest, size,
permission bits and nanosecond mtime. Full snapshot metadata is never overwritten.

For every new immutable file: write an exclusive temporary file in its final
directory, flush and fsync it, atomically link to the final name without
replacement, fsync the directory, remove the temporary link and fsync again.
Existing objects are fully verified before reuse. Publish all blocks first,
then trees bottom-up, then the snapshot. A published snapshot must only reference
durable complete objects. A process interruption may leave unreferenced objects
or temporary files; it must not invalidate older snapshots. `flock` serializes
writers and coordinates readers and is released automatically on process death.

## Source and restore boundaries

Linux/POSIX local filesystem is the supported platform. Paths are anchored using
directory file descriptors and O_NOFOLLOW. Only regular files and directories
are admitted. Symlinks (including source/root/parent components), sockets, FIFOs,
devices and unsupported path names are explicitly rejected, never skipped.
Hardlinks are stored as separate files with deduplicated content; sparse holes
are read as logical zero bytes. Preserve mode & 0777 and mtime, not ownership,
setuid/setgid, xattrs, ACLs, hardlink identity or sparse allocation.

Compare file identity/size/mtime/ctime before and after reading, compare directory
metadata, and perform a final metadata inventory before publication. This detects
ordinary source mutations; it is not an atomic filesystem or application snapshot.
The user must quiesce changing applications. Refuse source/repository nesting.

Validate all manifest schemas and names before restoration: no absolute paths,
`.`/`..`, empty names, slashes inside a component, backslashes, colons, NUL or
surrogate code points. Enforce bounded depth, no duplicate names, valid digest
syntax and chunk-size sums. Restore only to an absent target, first into a private
sibling staging directory. Verify every chunk and each reconstructed file hash,
fsync files/directories, then use Linux renameat2(RENAME_NOREPLACE) to publish.
No existing target is overwritten, including a concurrent destination creation.
On ordinary errors remove the owned staging directory; on process crash it can
remain hidden and is not presented as a completed restore.

## Interfaces and modules

- `boundary_vault/native/fastcdc.cpp`: standalone C++ stream processor.
- `boundary_vault/chunker.py`: build/discovery and checked frame iterator.
- `boundary_vault/fs.py`: descriptor-relative IO, lock, atomic publication.
- `boundary_vault/repository.py`: config and immutable object/tree/snapshot store.
- `boundary_vault/snapshots.py`: inventory, capture, diff, full verification.
- `boundary_vault/restore.py`: safe reconstruction and no-replace publication.
- `boundary_vault/cli.py`: `build/init/snapshot/list/diff/verify/restore/inspect`.

## Frozen V0/V1 validation and comparison protocol

Before production code, run the native boundary specification and real CLI
round-trip tests and retain the expected missing-implementation failures.
Use a polynomial Gear oracle that recomputes each rolling value as a weighted
sum over at most 64 bytes; it does not call the C++ or copy its recurrence.
Freeze known input recipes and expected boundaries. Check zero runs, periodic
data, empty/short tails, min/target/max, insertion and deletion, and buffers
1, 7, 4,096, 8,191 and 65,536 bytes.

For publication probes, exit a separate Python process at block/tree/snapshot
temporary-file-fsync and publication boundaries. Reopen the repository in new
processes: old snapshots must verify/restore; new snapshots are absent except
after snapshot publication, where they must verify/restore completely.
Corrupt an actual object on disk and require its hash/path/chunk offset in verify
output and an absent restore target. Corrupt/forge tree paths and whole-file
digests, test symlink/FIFO rejection, destination conflicts and source mutation.

Compare `fixed`, `gear`, `fastcdc` with identical min/target/max, SHA-256, zlib and
metadata schemas, across raw prefix insertion/deletion, incremental CSV, PNG and
ZIP rewrites. Record all histories, chunk counts, reused bytes, new object bytes,
tree/snapshot metadata bytes, input bytes, actual average chunks, elapsed time
and CPU time. Every version must restore byte-identically. These are compact
engineered fixtures, not general workload or paper-performance reproduction.

## Stages and remaining depth

V0 validated semantics and core failure probes. V1 delivered the complete package,
examples, real reopening and independent checks. Independent V1 review found
P11-SYS-001, a missing full-file-path bound in verify; V2 corrects it and awaits
independent recheck. The six observed capture interruption residues motivated
V3's actual explicit `recover` command. Its stricter graph/inventory checks,
cleanup contract and failure probes are in `docs/recovery-design.md` and
`docs/iterations.md`. V2/V3 independent approval remains the root's responsibility.
Metadata still scales with entry/chunk counts; recovery performs full scans and
hashing rather than an indexed fast path. No new performance superiority is claimed.
