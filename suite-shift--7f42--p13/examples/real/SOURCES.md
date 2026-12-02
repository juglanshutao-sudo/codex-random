# Debian archive excerpts

Each file contains factual binary metadata from the official Debian main amd64 Packages.xz for the named suite. The seeds are bzip2, xz-utils and liblzma-dev. The remaining five stanzas complete their positive dependencies within each original suite, including the libgcc-s1/libc6 cycle. The dependency fields and version strings are verbatim. Check upstream attribution and package-specific copyright via the Source name (or Package when absent) and the package archive; no binary code, package descriptions, or logos are bundled.

| Suite | Source file | SHA256 of complete compressed input |
| --- | --- | --- |
| bookworm | [Debian archive](https://deb.debian.org/debian/dists/bookworm/main/binary-amd64/Packages.xz) | 9e0b5aabb2465b3d2e7a7fe27f9913846277833f7a2826e7767acccff5b588c5 |
| trixie | [Debian archive](https://deb.debian.org/debian/dists/trixie/main/binary-amd64/Packages.xz) | be3d7d96a040eda0505c1808cccc67f183bbc05dff0842c50f88e6c396557412 |

These mirror URLs change as the archive updates. The shipped excerpts and their hashes pin the evaluation data and support offline reproduction. Regenerating the extraction itself requires the full inputs with exactly the given hashes. The extractor refuses a changed archive.

```sh
python3 tools/excerpt.py bookworm /path/to/bookworm-Packages.xz > /tmp/bookworm.Packages
python3 tools/excerpt.py trixie /path/to/trixie-Packages.xz > /tmp/trixie.Packages
cmp examples/real/bookworm.Packages /tmp/bookworm.Packages
cmp examples/real/trixie.Packages /tmp/trixie.Packages
```
