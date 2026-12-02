# Deb Delta · Debian 二进制包差异诊断

面向维护 Debian 包的工程师。两次构建的文件哈希不同，究竟是压缩方式、归档头，还是安装文件、权限、配置声明或维护脚本变了？此离线 CLI 读取两个本地包，将每条证据定位到具体归档层和路径。所有分析只读包内数据。

**Charter, 2026-12-01.** P14, Deb Delta, category C. Owner /root/deb. Directory deb-delta--4e0021--p14. Read two modern Debian binary packages and produce a reproducible human or JSON diagnosis suitable for a release engineer. Model install *inputs*. Local conffile decisions, package state and script effects require installation context.

## 运行

从当前项目目录执行。Python 3.10+，已实测 3.12.14。样例已随附，可直接比较。退出码 0 表示字节相同，1 表示有差异，2 表示输入、格式或用法错误。两包相同也可能都有错误的 MD5 声明，CI 若检查完整性，请另读每个输入的 `audit.issues`。

```sh
python3 -B debdelta.py examples/left.deb examples/right.deb
python3 -B debdelta.py --json examples/left.deb examples/right.deb > /tmp/p14-report.json
python3 -B test_debdelta.py
```

样例中，右包把 /etc/lantern.conf 的默认亮度从 3 改为 4，声明升级时删除旧配置，更改 postinst 脚本注释、链接目标及消息文件。消息的 MD5 声明仍是左包的值。权限从 0644 改为 0640（JSON 整数为 420 和 416）。本地用户的配置修改可能影响升级结果。样例脚本仅作静态读取，比对结果保留了脚本变化的证据，即使仅改变注释亦如此。

[实际文本输出](evidence/demo.txt) · [可重读的 JSON 报告](evidence/demo.json) · [独立 dpkg / tar / md5sum 对照](evidence/baseline.txt)

## Design and acceptance

Preserve outer ar member order and byte offsets, compare compressed and decoded SHA-256 separately, index tar member occurrences by canonical path with raw names, types, modes, owners, mtime, link target and header position. Correlate control files with packaged payloads. Report invalid/ambiguous declarations and evidence on each side even for a byte-identical pair.

1. For gzip levels on byte-identical tar streams, identify compression without attributing a payload edit. Compare decoded fingerprints to dpkg-deb independently.
2. Separate per-path content/type/link/permission effects, control script and conffile changes, ar/tar order and metadata. Preserve both occurrences when a tar path repeats. Refuse ambiguous control dispatch.
3. Check package-declared MD5 against actual regular-file contents, handle absent manifests and expose unchecked files. Keep errors distinguishable from identical and different archive pairs.
4. Rebuild the example packages from redistributable inputs, compare twice for stable output, exercise malformed and bounded inputs, retain actual CLI results.

## Evidence behind the workflow

Inspected 2026-12-01. The following are public documentation observations. Designing a compact CLI around them is our inference, without a claim of user adoption.

- Reproducible Builds asks Debian contributors to examine actual failing builds and diffoscope output, and identifies file ordering, umask and timestamps in issue reports. Its workflow covers many artifact types and leaves a Debian-specific summary to the investigator. [Debian contributor guide](https://reproducible-builds.org/contribute/debian/)
- Tar member ordering, timestamp, mode and numeric owner fields depend on build inputs. Prevention recipes alone cannot locate which field varied in two supplied artifacts. [Archive metadata](https://reproducible-builds.org/docs/archives/)
- The dpkg format defines required member order, extension handling, tar types and legal compression per member. It supplies reader constraints but no comparison algorithm. [deb(5)](https://manpages.debian.org/bookworm/dpkg-dev/deb.5.en.html)
- A conffile declaration uses an absolute path and may request removal on upgrade. Debian documents when a declared path must exist or be absent. A declaration alone does not tell which bytes are in this build. [deb-conffiles(5)](https://manpages.debian.org/trixie/dpkg-dev/deb-conffiles.5.en.html)
- MD5 declarations support integrity checks, and dpkg can generate them when omitted. The document describes syntax and shows root-relative paths. It cannot establish whether a particular digest matches. [deb-md5sums(5)](https://manpages.debian.org/trixie/dpkg-dev/deb-md5sums.5.en.html)
- Maintainer script names identify the installation or removal phase and upgrades can use both old and new scripts. Comparing their archived bytes identifies changed inputs but cannot predict the effects of running them. [Debian Policy §6](https://www.debian.org/doc/debian-policy/ch-maintainerscripts.html)

## Reading the result

`inputs[]` records each supplied path, byte length, package hash, ar inventory, per-role decoded tar digest, the parsed control fields and declaration audit. To locate a member in the source .deb, use ar header/data offsets. Tar offsets in findings address the corresponding **decoded** control/data stream, starting at 0. Occurrence numbers start at 1. The first mismatch in the outer archive can be a decimal member size even when a later tar entry explains the difference.

A compression finding with equal decoded hashes isolates the wrapper layer. A codec-name change is visible even with changed decoded bytes. With different decoded contents and the same codec the report cannot infer an independent compressor-option change. Tar metadata includes mtime, which may also be observable on a deployed filesystem. Data archive records model paths and attributes offered for unpack. The comparator does not emulate dpkg upgrades, diversions, user edits, triggers or script execution. Script phases give context, hashes establish byte changes. A changed configuration default and a changed conffile declaration are independent findings.

Each declared MD5 receives a source line, expected and computed digest, and status. Unlisted regular files remain visible as coverage information. A missing optional manifest is reported as absent. A stale digest is an integrity discrepancy inside that package. These MD5 values do not authenticate a publisher. Duplicate payload paths retain occurrence-level evidence and ambiguous checksum targets are reported. A hardlink can inherit a uniquely seen earlier target's digest. Unresolved targets remain explicit.

## Supported input and failure behavior

Modern ar-based Debian packages, normal old/ustar/GNU tar members and GNU long names/links. Control compression supports none, gzip, XZ or Zstandard. Data additionally supports bzip2 and legacy LZMA. Zstandard needs the local zstd CLI on PATH. Other formats run on Python's standard library. XZ/LZMA support a single stream. PAX, sparse extensions, ar long-name tables, nested or repeated control entries and unsupported type flags produce errors. Absolute tar member paths and parent components are rejected. Symlink targets are recorded as strings. No member is installed, executed or extracted to a filesystem path. The zstd decoder receives archive bytes in a temporary file.

Boundaries are 64 MiB per input and per decoded tar, 25,000 headers per indexed archive and 2 MiB per control file/long-name extension. A truncation, unsupported compressor, bad tar checksum/size/terminator or input error produces a diagnostic on stderr and exit 2. Use local files of the documented size. This is a structural comparison of supported packages, not a universal package-policy validator.

## Reproduction, licensing and stage log

- **V0.** Built a genuine package, rewrote only the compressed data member with GNU ar, and asked dpkg-deb to decode both. Separate compressed hashes produced the same decoded tar hash. Repeat with `python3 -B evidence/probe.py`. [Captured output](evidence/v0.txt)
- **V1.** Integrated layered comparison, MD5/conffile checks and an offline CLI. Rebuild with `python3 examples/build.py /tmp/p14-build`. Both rebuilt packages matched the distributed examples byte for byte on the tested toolchain. Run `python3 -B evidence/baseline.py` and `python3 -B test_debdelta.py`. Tests independently read both tar streams through dpkg-deb and selected file bytes through GNU tar. Additional generated cases cover malformed headers, order, long names, duplicate paths, hardlinks, missing declarations and gzip/XZ/Zstandard. [Test transcript](evidence/tests.txt)
- **V1 comparison gap recorded before review.** At V1 an integrity warning identified a line and path. For a changed package with hundreds of declarations, summarizing *which previous mismatches were repaired or introduced* required reconciling the two inputs' audit lists. Independent review exercised this workflow on re-ordered declarations.

All source, example text, script comments, fixture generator and the generated example packages are original and distributed under the [MIT license](LICENSE). Tool binaries are system dependencies and are not bundled. Python is PSF licensed, dpkg-deb and GNU binutils/tar/coreutils are GPL family tools, and the zstd CLI is obtained separately. Exact dpkg/ar/tar/zstd versions appear in the independent baseline. No remote package download or installation is needed.

### V2 · Physical records in control metadata

The reviewer built a package whose Description contains U+2028 and another with a correctly checksummed U+2028 in its filename. Both exposed the same failure in Python Unicode line splitting. V2 parses physical LF records, supports ordinary CRLF terminators and preserves Unicode characters inside names and field values. Both original cases now exit 0 on self-comparison with empty audit issues; the same truncated input still exits 2. The additional regression builds an actual dpkg package containing that character in its control field, MD5 path and conffile declaration. It checks the description with dpkg-deb and its file with GNU md5sum. [Independent findings](reviews/independent.md) · [Replayed observations](evidence/v2-replay.txt) · [V2 tests](evidence/v2-tests.txt)

### V3 · Compare integrity across builds

校验声明顺序改变时，按安装路径对应两侧结果。`checksum_transitions` 保留两边的原始行号、声明值、计算值与状态。只有旧状态为 mismatch 且新状态为 match 才判定修复。删除声明会失去验证能力，报告会单列这种变化。

```sh
python3 -B debdelta.py examples/before.deb examples/after.deb
python3 -B examples/build_transitions.py /tmp/p14-new-checks
python3 -B test_debdelta.py
```

The new pair has identical payload streams. Reordering and changing only the manifest introduced a mismatch for a, repaired b, removed the declaration for previously stale c, and first exposed a mismatch for d. Each row links to both sides' original declaration evidence. Duplicate declarations retain every occurrence and prevent a verified-repair classification. Matching paths that remain verified and line-order-only changes produce no integrity transition. A malformed row lacking a usable pathname stays in the per-input audit. The original example report now includes this additive field.

Both new demo packages reproduced byte-for-byte. The reviewer’s independent reordered two-file pair also yielded a introduced-mismatch (lines 1→2) and b repaired-mismatch (2→1). The ten final tests read effective digests with GNU md5sum on dpkg-deb/GNU tar payload output and compare the archived declaration lines. [Readable report](evidence/transitions.txt) · [Reopenable JSON](evidence/transitions.json) · [Final test run](evidence/v3-tests.txt)

## 独立复验

[首次独立评审](reviews/independent.md) · [最终复验](reviews/final.md)
