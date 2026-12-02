# Independent release recheck · RevisitCarry

**PASS.** The frozen CLI closes both V1 defects. The source-backed audit distinguished an altered source envelope from a byte-identical portable archive.

Reviewer `/root/release_systems` ran the archived project at `a91f127e88b4d9645f14ecf70f6a61474b21c0c9` on Linux with CPython 3.12.14, 2026-12-02 UTC. The SHA-256 of `revisitcarry.py` was `4c30f936689da5a464cb7013c7bd61e06406ed1ac1e23164b5458a53efbeda73`.

| Exercise | Observation |
| --- | --- |
| `python3 -B -m unittest discover -s tests -v` | All 20 tests passed. |
| Original reviewer archives | Used the original `cross.warc` and `http-short.warc` with SHA-256 matching the V1 report. The mixed SHA-256 → SHA-1 chain exported, verified three records and two edges, passed source-backed audit and yielded the expected 12 bytes (`fe5cd85c6a3b84c07ba969ace4a9a406b284908b641ae9218e6a01172d3d8676`). The declared 99-byte response with only 12 stored bytes exited 2 with an HTTP Content-Length diagnostic. The undamaged all-SHA-1 control passed. Ambiguous and byte-damaged controls returned 2. Each rejected export produced only the diagnostic manifest. [Fixture recipe and checksums](acceptance.md) |
| Heritrix with an external reader | Ran `python3 -B tools/check_heritrix.py /workspace/scratch/warc-samples` using warcio 1.7.5 and the four pinned files. The two header/body comparisons passed with 68,639 and 75,331 bytes. Both re-exports were byte-identical and both missing-origin controls returned 2. |
| Archive member ranges | Exported the shipped example with the two inputs in reversed order. The compressed result matched the shipped delivery. Using Python's gzip reader, independently decompressed each of the three listed byte ranges and compared it to the listed slice of its uncompressed original. All three matched. Source audit JSON matched the shipped evidence. |
| Changed source attribution | Increased the second row's source offset by one. Standalone verification still confirmed the three member records. Source-backed audit exited 2 and named record 2. Restored the manifest, then gzip-compressed `a-original.warc` with `mtime=0` under the same input basename. A new export yielded identical compressed delivery bytes. Auditing the original delivery against that changed source exited 2 on source identity. Auditing the new delivery against the repacked source passed. |

Run `export`, `verify`, `payload` and `audit` with the forms in the [README](../README.md). These results cover the documented offline HTTP/1.x WARC closure, two genuine Heritrix sample pairs, and the stated provenance checks. Browser replay, unsupported transfer codings and collection-scale performance were outside this recheck.
