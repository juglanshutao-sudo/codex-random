# P06 independent index and interoperability review

Reviewer /root/p12, 2026-12-01 UTC. Fresh read-only export of project commit 515fdc0af6f3ed919cc02c9011fef272585cbf94. Python 3.12.14, zlib 1.3.2, HTSlib bgzip 1.21.

`python -B -m unittest discover -v` passed all five tests. With the previously provisioned bgzip executable and its shared library directory on PATH and LD_LIBRARY_PATH, `python -B compare_bgzip.py` passed both cross-reader tests and generated identical 40/72-byte indexes for the small archive and 281,600-byte ramp.

**High — an embedded empty block rejects a valid appended archive.** Concatenate two exact copies of the 124-byte fixture. The output still ends with the required canonical marker. Python gzip and bgzip both decode the full 24 bytes, `abcdEFGhijklabcdEFGhijkl`. HTSlib reindexes the stream into (32,4), (63,7), (124,12), (156,16), (187,19), skipping the inner empty block. Atlas index and verify reject the archive at compressed offset 96. Using the HTSlib sidecar for slice offset 10, length 5 fails at the crossed boundary; the correct answer is `klabc`. The BGZF spec explicitly describes this append case and an interior marker’s insignificance in [SAMv1 §4.1.2](https://samtools.github.io/hts-specs/SAMv1.pdf). Update scan and extraction so interior empty blocks consume compressed space without contributing an index entry or output bytes. A corrupt inner block should still fail verification.

```sh
cat fixtures/three.bgz fixtures/three.bgz > /tmp/joined.bgz
bgzip -dc /tmp/joined.bgz
bgzip -r /tmp/joined.bgz
python block_atlas.py verify /tmp/joined.bgz
python block_atlas.py slice /tmp/joined.bgz 10 5
python block_atlas.py index /tmp/joined.bgz -i /tmp/atlas-joined.gzi
```

Fresh verification should compare the rebuilt sidecar to bgzip and cover both sides of the opaque empty member.
