# Format 1 and chunker profile bv-fastcdc-1

The format is local, unencrypted and unauthenticated. SHA-256 identifies bytes
and detects accidental corruption; it is not a keyed authenticity guarantee.
All hashes are lowercase 64-character hexadecimal strings.

## Repository graph

| Path | Contents | Identity |
| --- | --- | --- |
| `config.json` | Canonical JSON with format 1, random 32-byte repository ID, chunker, compression and encrypted=false | Fixed filename; strict fields |
| `.lock` | Advisory flock anchor, regular file | Not content-addressed |
| `objects/HH/HASH` | 13-byte header followed by raw or compressed bytes | SHA-256 of uncompressed bytes |
| `trees/HASH.json` | One directory and its entries | SHA-256 of the exact JSON file bytes |
| `snapshots/HASH.json` | Root tree, profile, counts, time, label, repo ID | SHA-256 of the exact JSON file bytes |

Canonical JSON is UTF-8, sorted keys, compact separators, no NaN or infinities,
no ASCII-only escaping requirement, followed by exactly one newline. Duplicate
fields, duplicate directory names, noncanonical encodings and unknown fields
are rejected. Directory entries are sorted by Python Unicode code point order.

Object header: ASCII `BV01`, one codec byte (0 raw or 1 zlib), then an unsigned
64-bit **big-endian** uncompressed byte count. The remainder is one raw payload
or one complete zlib stream with no trailing bytes. Encoder uses zlib level 6
only when compressed payload length is smaller than raw length. Decoder bounds
expansion by the declared count, requires count ≤ repository maximum chunk
size, and verifies declared length and plaintext SHA-256. Zero-length objects
are invalid; empty files have zero chunk references and the SHA-256 of empty bytes.

Tree: `{format,mode,mtime_ns,entries}`. A directory entry has `{name,type:"dir",tree}`.
A file has `{name,type:"file",mode,mtime_ns,size,sha256,chunks}` where each chunk is
`{id,size}` in file order. Chunk lengths must sum to file size. Permission range
is 0..0777; mtime is signed 64-bit nanoseconds. File sizes and counts are bounded
by 2^63-1. Tree serialized size is limited to 32 MiB, snapshots to 1 MiB and
config to 64 KiB. Directory depth ≤128, relative UTF-8 path bytes ≤4096.

Snapshot: `{format,repo_id,created_ns,label,source_name,tree,counts,chunker,compression}`.
Counts are `{files,directories,bytes,chunk_references}`; directory count includes
the root. Full traversal must reproduce those counts. The source's absolute path
and host identity are intentionally not captured. `latest` sorts by created_ns
then full ID; timestamps order records, not filesystem simultaneity.

## Exact chunk boundary rules

Default min/avg/max = 2048/8192/65536. The gear table has 256 uint64 values:
for byte b, start with `(b+1)*0x9e3779b97f4a7c15 mod 2^64`, apply xor-right-30 and
multiply 0xbf58476d1ce4e5b9, xor-right-27 and multiply 0x94d049bb133111eb, then
xor-right-31, taking multiplications modulo 2^64. First three values are
16294208416658607535, 7960286522194355700, 487617019471545679.

For each new chunk, reset fp=0, skip the first min bytes, then at zero-based
candidate offset i update `fp = (2*fp + Gear[data[i]]) mod 2^64`. A successful
mask test cuts **before** data[i]. The lookahead byte is reconsidered as the first
byte of the next chunk's skipped region. This follows Algorithm 1's return-i
convention and is not interchangeable with an include-the-triggering-byte variant.
If there is no earlier cut, max forces one. EOF emits the remaining nonempty tail.

Let b=log2(avg). Effective mask bits are b+n before avg and b-n at/after avg for
FastCDC normalization n; unnormalized Gear uses b in both regions. For effective
counts 11, 13, 15 use 0x0000d90003530000, 0x0000d90303530000,
0x0003590703530000 respectively (paper parameters). Otherwise set bits at
`16 + floor(34*j/count)` for j in 0..count-1. This generalization and table are
our stable profile, not the authors' original table or another library's format.
Fixed mode cuts at avg; it uses the same object and metadata representations.

Input buffers only control read syscalls. Native retained content is bounded
by max+read_buffer bytes plus small state. Python receives at most one chunk,
but retains directory/metadata references; metadata size is not constant memory.

## Durability and accounting

All writes use exclusive temporary files `.tmp-<uuid>`. After file fsync,
linkat-equivalent `os.link` publishes without replacement; directory fsync makes
the new name durable. Temporary link removal and another directory fsync follow.
Data is published before reachable trees, and the root snapshot is published last.
Existing content is verified before reuse. A lock serializes access in this
release. Reader operations and recovery dry-runs take a shared lock; capture and
recovery apply take an exclusive lock.

`new_object_bytes` counts actual encoded object file lengths, including 13-byte
headers. `new_raw_bytes` counts their plaintext length, `reused_bytes` counts
references to existing objects (including intra-snapshot reuse). Tree/snapshot
bytes are separate. The demo also measures file `st_size` growth and file allocated
blocks (`st_blocks*512`); those exclude directory, inode and journal allocation.
Compression CPU cost is measured around zlib compression; total CPU includes the
Python process plus its native chunker children. Times are local observations.

An interrupted capture can leave temporary files, data and trees unreachable
from any published snapshot. V1 never deletes that residue automatically. There
is no retention/prune operation. No physical-power-loss experiment is claimed.

Version 1.1.0 keeps format 1 and adds explicit `recover --apply`. Temporary names
recognized for cleanup must match `.tmp-` followed by exactly 32 lowercase hex
characters; partial temporary bytes are allowed within the containing namespace's
normal size limit. Ordinary orphan objects must pass header, decompression,
length and plaintext-hash validation. Orphan trees must pass their own canonical
JSON/hash/schema validation; their unrooted references need not form a complete
snapshot. Every published root, including all reconstructed-file hashes and full
UTF-8 path bounds, must validate before any candidate can be removed. Unknown or
corrupt entries block cleanup. Published snapshot names are never candidates.

The recovery plan token is SHA-256 of a canonical inventory including repository
ID, directory device/inode/mode, file identity/size/mode/mtime/ctime/link count and
raw-byte hashes. It is a local state comparison token, not a signature or portable
archive identity. It excludes access times, which ordinary reads may update.
Successful unlinks fsync their parent directories; rerunning after interruption
recomputes reachability and handles the remaining names. Empty shards stay in
place. See `docs/recovery-design.md` for concurrency and replacement boundaries.
