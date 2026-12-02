# P11 owner report — V1 implemented, independent review pending

Owner `/root/p11`; project `20261202-d5305138-P11`; directory
`boundary-vault--d5305138--p11/`. No Git operation, shared-index edit, other-project
write or subagent dispatch was performed by this owner. The root agent controls
saved source targets and independent reviewers. This report is not self-approval.

## Delivered behavior

A standalone C++20 streaming FastCDC/Gear/fixed chunker and Python standard-library
CLI implement `build/init/snapshot/list/diff/verify/restore/inspect`. The repository
stores immutable SHA-256 content objects, directory trees and final snapshot
manifests. Compression is zlib level 6 only if smaller. The default min/target/max
is 2/8/64 KiB with normalization level 2; the exact own Gear table and boundary
convention are versioned in `docs/format.md`.

Snapshot capture admits ordinary files and directories, preserves empty
folders/files and mode & 0777 / mtime, rejects symlinks and all special types,
checks source identity/metadata before and after reads and again before commit.
Data objects are written and fsynced before trees, and trees before the snapshot.
Atomic hard-link publication never replaces an existing object; containing
directories are fsynced. Existing content is verified before reuse. Kernel flock
serializes writers and releases automatically on process death.

Restore validates all metadata and relative paths, reconstructs each file in a
private sibling directory, validates each chunk and whole-file SHA-256, fsyncs,
then publishes using Linux renameat2(RENAME_NOREPLACE). Existing targets and
symlink parents are refused. A corruption failure leaves no visible target.
`verify` emits snapshot/path/chunk-index/offset/digest diagnostics.

## Files and entry points

| Area | Files |
| --- | --- |
| Native core | `boundary_vault/native/fastcdc.cpp` |
| Python core | `boundary_vault/chunker.py`, `fs.py`, `format.py`, `repository.py`, `snapshots.py`, `restore.py`, `cli.py` |
| Package | `pyproject.toml`, `setup.py`, `MANIFEST.in`, `Makefile`, `LICENSE` |
| Explanation | `README.md`, `docs/design.md`, `docs/format.md`, `docs/references.md`, `docs/plan.md` |
| Validation | `tests/test_v0.py`, `test_chunker.py`, `test_store.py`, independent `tests/oracle.py`, frozen `tests/fixtures/known-answer.json` |
| Reproduction | `scripts/demo.py`, `failure_probes.py`, `plot_results.py`, `package_check.py`, `examples/protocol.json` |
| Exported evidence | `evidence/demo/results.json`, `summary.csv`, `boundaries.json`, PNG/SVG figures; `evidence/failure-probes.json`, `package-check.json`, `v1-tests.txt` |
| Installation artifacts | `releases/boundary_vault-1.0.0.tar.gz` and `releases/boundary_vault-1.0.0-py3-none-linux_x86_64.whl` |
| State | `project.json`, `docs/iterations.md`, `docs/reviews/README.md` |

No external dataset, credential or third-party source code is bundled. Runtime
binaries, caches, source fixture repositories and temporary environments are
rebuildable and ignored; small installation artifacts and evidence are retained.

## Actual verification commands and outcomes

Commands run from the project root on Linux, Python 3.12.16, g++ 14.2.0.

| Command | Observed outcome |
| --- | --- |
| `python3 -m boundary_vault build` / direct `build_native()` | C++20 compilation succeeded with -O2 -Wall -Wextra -Wpedantic |
| `python3 -m unittest discover -s tests -p test_v0.py -v` before code | 2 real expected failures; preserved in `evidence/v0-red.txt` |
| Same V0 command after implementation | 2 tests passed; `evidence/v0-green.txt` |
| `python3 -m unittest discover -s tests -v` | 18 tests passed after the empty-directory parameter regression was fixed |
| `python3 scripts/failure_probes.py --out evidence/failure-probes.json` | Six true subprocess exits at block/tree/snapshot temp-fsync and published boundaries; old snapshots all verified/restored. New snapshot absent until final publish; after publish it verified/restored. Actual on-disk bit flip localized; restore refused without target. |
| `python3 scripts/demo.py --out evidence/demo` | 36 versions across 4 formats × 3 chunkers × 3 versions; every version reopened, verified and restored byte-identically. Disk file-length deltas matched reported object+tree+snapshot bytes. |
| `python3 scripts/package_check.py --out evidence/package-check.json` | Source archive → wheel → clean venv install; import confirmed from installed site-packages; console command run outside source cwd; 210123 bytes restored with exact SHA-256 equality. |
| `python3 scripts/plot_results.py --input evidence/demo --out evidence/demo` | Comparison and chunk-boundary PNG/SVG exports generated; both PNGs actually opened with view_image and inspected by owner. Labels, boundaries and limitations readable. These are plots, not screenshots, and this is not independent visual approval. |

The independent polynomial oracle recomputes the Gear hash as a weighted sum
instead of maintaining the native recurrence. Frozen 131071-byte input hash and
boundaries, insertion/deletion fixtures, five buffer sizes, empty/short tails,
periodic and zero runs, and other target-size bounds were checked. Known-answer
and oracle tests are not wrappers around production output.

Storage tests additionally exercise valid-SHA malicious names (`../`, absolute,
backslash, drive-like and empty), incorrect whole-file digest despite valid
chunks, corrupt existing object reuse, Unicode filenames, metadata, hardlink
policy, source mutation, target preservation and lock contention. No physical
power-cut, network filesystem, Windows/macOS or hardware throughput claim is made.

## Measured comparison, including mixed outcomes

Each cell is **duplicate raw history bytes avoided / total new repository file
bytes after compression**, including object headers, tree and snapshot metadata.
The same deterministic input history and format were used across all methods.

| History | Fixed | Unnormalized Gear | FastCDC |
| --- | --- | --- | --- |
| RAW | 0.00% / 3,185,660 B | 66.03% / 1,099,742 B | 65.92% / 1,104,599 B |
| CSV | 32.81% / 437,329 B | 65.10% / 231,856 B | 65.27% / 233,934 B |
| PNG | 6.96% / 556,467 B | 7.91% / 549,252 B | 9.69% / 539,254 B |
| ZIP | 0.00% / 1,595,582 B | 8.25% / 1,461,367 B | 10.29% / 1,431,103 B |

Raw and incremental CSV histories strongly benefit from content-defined cuts in
these fixtures. PNG/ZIP rewrites have much less reuse. Unnormalized Gear stored
slightly fewer bytes than FastCDC for raw and CSV here, so normalization is not
claimed to always win. CPU and wall times, actual mean chunks, metadata and
compression costs are all retained in JSON/CSV. One local run per cell and small
engineered histories do not establish representative workload or performance
superiority. This project is a foundational system, not counted as a research
hypothesis success.

## References and original contribution

Actually read the FastCDC authors' USENIX paper (Algorithm 1, normalization and
metrics), Restic design (immutability, tree graph and publish ordering), Borg
stable architecture (transaction semantics, chunk identity, metadata memory),
and Restic backup/restore workflows. Exact URLs, reading limits, demand evidence
and attribution are in `docs/references.md`. The original brief USENIX PDF URL
returned 404, so the official USENIX CDN copy was read. No throughput numbers from
those references are represented as our own measurements.

The contribution is the working inspectable combination, explicit byte-level
profile and durable local storage semantics, with independent checks and failure
probes. FastCDC is an existing method, not a claimed new algorithm.

## Remaining limits, V2 and a substantive V3

**V2 remains pending** independent review at the root's saved source target.
Reviewers should inspect the failure semantics, source-change limits, path and
schema validators, C++ lookahead boundary, installed package and test oracle.
The owner has not issued an independent pass.

Every one of the six abrupt-exit experiments left one hidden temporary file;
pre-snapshot failures can also leave unreachable blocks/trees. This is benign for
visible snapshots but a concrete reliability/space gap. The recommended **V3** is
an exclusive-lock `recover` command: dry-run reports reachability and residues,
explicit `--apply` removes only validated unreferenced entries, fails closed when
any published graph is corrupt, and survives interruption with retained snapshots
still byte-identical. This is not implemented or counted as completed yet.

Other limits: data is **unencrypted and unauthenticated**; no secure-backup claim.
Only Linux local filesystem semantics have been tested. Source checking is not an
atomic multi-file snapshot; applications need to be quiescent. Ownership, ACLs,
xattrs, sparse allocation and hardlink identity are not restored. Streaming file
content memory is bounded by chunk/buffer sizes, while metadata grows with file
and chunk references; each directory tree JSON has a 32 MiB cap. No remote storage,
retention, automatic garbage collection, pack index or file cache is implemented.
`verify --all` checks published reachable snapshots, not unreferenced residue.
The same-user adversarial mutation of the filesystem is outside the threat model.

An actual V1 self-found bug (empty directory bypassed invalid read-buffer checks)
was reproduced before fixing, with the red trace preserved. Validation now runs
at capture entry. This is recorded as a V1 correction rather than mislabelled V2.

## Saving and handoff

All project changes are within the assigned directory. Root was notified at the
first native checkpoint and first full CLI checkpoint. `evidence/source-manifest.json`
records source file hashes for review binding; root supplies authoritative Git
commits and remote-save evidence. No remote SHA or independent approval is invented.
