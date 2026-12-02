# Wire format and recovery

The empty file is a valid journal. Transactions are numbered from one in physical order. All integers are unsigned and big-endian. Each transaction consists of the following fields.

| Offset in transaction | Bytes | Purpose |
|---|---:|---|
| 0 | 4 | ASCII JKT1 |
| 4 | 8 | Consecutive transaction number |
| 12 | 4 | Canonical payload byte length, 13 through 1,048,576 (the shortest legal batch is [["del","a"]]) |
| 16 | 4 | IEEE CRC-32 of payload, as returned by zlib.crc32 |
| 20 | 4 | CRC-32 of the preceding 20 header bytes |
| 24 | N | Compact UTF-8 JSON array of ordered operation arrays |
| 24+N | 16 | ASCII JEND, u64 number and u32 header CRC |

JSON uses Python json.dumps with ensure_ascii=False and separators comma and colon, UTF-8 encoded. Each operation is an array of strings. Repeated keys are allowed. The reader validates the header checksum before trusting its length, then validates the payload checksum, canonical operation grammar and complete bound footer before applying any operations. Reads allocate up to one payload plus the live key map and the list of commit offsets. Each append replays the full journal before writing. A long sequence of tiny appends therefore incurs quadratic cumulative scan time. CRC detects ordinary accidental damage and offers no authenticity guarantee. An application storing hostile or authenticated data would need a different integrity model.

## Crash vs corruption

An exact end after a commit is clean. A matching incomplete marker or header, or a short plausible payload at the end, exposes the last fully committed prefix and is reported as torn_tail. A checksum mismatch, impossible header sequence or marker mismatch is corrupt, including at EOF. A partial big-endian header length must still admit a legal length. The payload prefix must be a path through the canonical UTF-8 operation grammar, with an accepting state reachable in exactly the number of missing bytes. This accounts for partial multi-byte code points, canonical escapes, nonempty keys, and the closing syntax of complete operations. With one to four bytes missing, linear elimination over the CRC-32 bit contributions recovers the only possible suffix or proves none exists. That suffix must also complete the grammar. For longer gaps the parser checks syntax and length, and defers CRC until the full payload is available. Some combined damage and truncation can therefore look like an interrupted append. fault_at is the start offset of the first suspect header, body or footer. Checksums alone cannot localize the changed byte. The parser stops at the first failure. It never jumps ahead to replay subsequent operations on an unknown state.

The recovery model assumes a torn append left a byte prefix of the intended file. A discarded suffix and a missing suffix can be indistinguishable from bytes alone. Corruption inside an incomplete field can also be ambiguous until its checksum becomes available. An exact old transaction prefix is a valid file; detecting loss of later complete transactions requires an external end marker or backup. repair is an explicit truncation for a known interrupted append. Preserve a copy and investigate externally if history or media damage is uncertain.

## Durability and concurrency

Cooperating local processes share a persistent sidecar named .kiln-NAME.lock. Readers acquire a shared flock. Appends, repair and compaction acquire an exclusive flock before opening the journal and hold it through all writes and syncs. Keeping the same named sidecar across replacement prevents a process waiting on the obsolete data inode from appending to an unlinked file. Leave the sidecar in place. The directory must be writable and controlled by cooperating clients. The program rejects journal symlinks, multiply linked files and the reserved .kiln- prefix. External mutations, network mounts, filesystem failure and lock-file replacement by other tools fall outside this model.

Append acknowledges after file and directory fsync. A failed acknowledgement leaves the caller with an indeterminate outcome; inspect before retrying if another writer could have intervened. Compaction stages as many bounded snapshot batches as required in a temporary peer file, preserves permission bits, syncs it, atomically replaces the original, then syncs the containing directory. Every open acquires the sidecar first, so readers see a complete old or complete new snapshot. Compaction resets history and numbering, and an empty snapshot becomes a zero-byte file. A process killed before replacement may leave an unused staging file. After all clients have stopped, it can be removed. ACLs, ownership copying and physical power-loss simulation are outside the exercise.

## Reference comparison

| Material read | Implemented comparison | Remaining gap |
|---|---|---|
| SQLite database file format §4.1 describes commit-bearing WAL frames, salts and frame validity. [SQLite](https://sqlite.org/fileformat2.html#walformat) | A second marker binds transaction number and verified header. Every byte cut is checked against committed states. | Single sequential log, with full scans and exclusive compaction, offers neither SQLite page checkpoints nor concurrent snapshot isolation. |
| LevelDB document describes checksummed typed records, 32 KiB blocks and fragmentation. [LevelDB](https://github.com/google/leveldb/blob/main/doc/log_format.md) | Header length has its own CRC and the complete payload has a CRC. Every one-bit mutation in the example gives an error. | No block-level resynchronization or fragmented user record. Failing closed retains a trustworthy prefix. |
| Linux fsync(2) explains file versus directory-entry persistence. [Linux manual](https://man7.org/linux/man-pages/man2/fsync.2.html) | Appends sync the file and directory. Compaction also stages in the same directory and calls replace. | Results cover local software behavior; no evidence here about specific controller caches or physical power cuts. |
| SQLite testing §3.3 describes systematic failure injection followed by a reopened integrity check. [SQLite testing](https://www.sqlite.org/testing.html#crash_testing) | The deterministic campaign compares reopened states with a separately specified model. | No simulation of out-of-order physical sector persistence, random stale sectors or interactions among filesystem bugs. |
