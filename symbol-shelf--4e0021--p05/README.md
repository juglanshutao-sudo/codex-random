# Symbol Shelf · 为自己的发布版本打包调试符号

发布工程师交付精简的 Linux ELF 程序后，可以用本工具为同一次构建选出独立调试文件，保存为可迁移的目录。拿到该版本的链接地址后，工具会从目录中找到对应文件并解析出函数名和源码行。报告保留每个候选文件的选择依据和 SHA-256。

## 两分钟演示

环境为 Linux、Python 3.11+，查询地址需 GNU addr2line。示例与测试另需 GCC、GNU nm、objcopy、strip。实现只依赖 Python 标准库。演示目录须是尚未创建的路径。

```sh
python example/demo.py /tmp/shelf-example
python shelf.py resolve --shelf /tmp/shelf-example/relocated \
  --binary /tmp/shelf-example/release/meter 401126
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_shelf
```

示例从仓库自带的 C 源码编译出两个不同版本，移动正确的伴随文件，只留下已剥离符号的可执行程序。演示脚本自动用 nm 确定当前构建的地址；上面显式传入的地址来自[本次实测输出](evidence/demo.json)。在本次构建中，精简程序正常输出 42，独自查询返回 `??:0`。移动符号目录后，同一地址解析为 `scale_ticks`，源码为 `/src/meter.c:4`。编译器与链接器会影响地址和指纹。/src 是构建时记录的逻辑源码目录，示例源码见 [example/meter.c](example/meter.c)。

## Pack and resolve your own builds

```sh
python shelf.py pack --binary release/app release/tool \
  --candidate saved/app.debug saved/tool.debug previous/app.debug --out release-symbols
python shelf.py resolve --shelf release-symbols --binary release/app 0x401126 401140
```

Run pack with explicit input paths and a new destination whose parent exists. Capture stdout to retain the JSON report on rejected matches. A successful shelf contains manifest.json and copied debug data under .build-id/xx/rest.debug. Debuglink-only binaries use by-sha256/digest.debug and resolve through this CLI. For build-ID shelves, the shelf root has the global-debug-directory layout documented by GDB. The acceptance test uses GNU addr2line directly on the selected member, through the CLI.

Provide hexadecimal **link-time virtual addresses**. For PIE or shared-library runtime PCs, obtain the link-time address using the correct load mapping before lookup. Resolve confirms that the binary matches an archived release fingerprint and verifies the stored member against its manifest before invoking addr2line. Exit 0 means every address returned a source line. Exit 1 means at least one source line is unknown. Exit 2 indicates a command error or a pack with unresolved inputs.

### Selection rules

| Release metadata | Required evidence |
|---|---|
| GNU build ID and .gnu_debuglink | Matching build ID, full-file debuglink CRC32, and compatible ELF class, byte order, machine and object type |
| GNU build ID alone | Same build ID and compatible ELF metadata |
| .gnu_debuglink alone | Recorded companion basename, matching CRC32 and compatible ELF metadata |
| Neither | No match possible |

Every selected companion must contain a nonempty on-disk .debug_line or .zdebug_line section. The comparison uses GNU note owner and type, independent of section name. Build-ID matching permits renaming companion files. Byte-identical aliases are grouped by SHA-256. Distinct files satisfying the available evidence create an ambiguity. Different files selected for the same output path also prevent publishing the shelf. Staging allows the entire bundle to be rejected when one release cannot be resolved. The manifest includes original CLI path strings for traceability, and relocation uses member paths relative to the shelf root.

## Evidence and applicability

- **Observed, October 13, 2025.** A systemd maintainer documented a test whose symbols had moved into a separate debuginfo package, changing whether source symbols could be located. This project targets offline artifact selection and packaging. The reported namespace lookup behavior remains outside its scope. [systemd issue 39288](https://github.com/systemd/systemd/issues/39288)
- **GNU GDB.** The separate-debug manual specifies the two lookup mechanisms, the target byte order of the CRC, and the directory scheme derived from a build ID. It is the reference for the layout and match metadata. Shelf additionally records all selected and rejected candidates for the release set. [GDB separate debug files](https://sourceware.org/gdb/current/onlinedocs/gdb.html/Separate-Debug-Files.html)
- **GNU Binutils.** GNU objcopy provides the extraction and debuglink creation used by our demo. The CLI handles selection after files from multiple builds have been collected. [objcopy manual](https://sourceware.org/binutils/docs/binutils/objcopy.html)
- **KDE Heaptrack.** Its test-sysroot README prepares a stripped test input with a separate libc debug file and describes the lookup arrangement. Shelf's demonstration builds its own original source and relocates the resulting package. [Heaptrack test fixture](https://raw.githubusercontent.com/KDE/heaptrack/master/tests/auto/test_sysroot/README.md)

**Inference.** A release team retaining several sets of companions could use the selection manifest to find an overwritten debug file or an incorrect build. These sources establish actual symbol lookup workflows. Adoption and time savings have not been measured.

**Scope.** V1 supports ELF32/64 with section headers, byte orders defined by ELF, GNU build IDs 2–128 bytes long, GNU debuglink and embedded DWARF line sections. It does not reconstruct ET_REL relocation addresses, fetch network symbols, handle split DWARF (.dwo/.dwp), bundle source code or infer ASLR load biases. A line-section header is an eligibility check. It cannot guarantee that every address has a line, especially for optimized, hand-written assembly or damaged objects. CRC32, build IDs and a local SHA-256 manifest support consistency checks, without authenticating the original build producer.

## Development record

- **V0.** Before the matcher, used GCC and binutils directly. Stripped binary returned an unknown location, while the detached companion resolved the exact function and line. [Charter](evidence/charter.md) · [observed probe](evidence/v0.txt)
- **V1.** Added ELF metadata parsing, multi-release candidate selection, all-or-nothing publishing and relocation-aware address lookup. Seven tests exercise actual separate artifacts, corrupted CRC, missing/ambiguous identities, content tampering, SHA-based aliases, no-ID debuglinks and a big-endian ELF32 header. [Demonstration output](evidence/demo.json) · [test results](evidence/tests-v1.txt)

The demo's C source, Python implementation and generated fixtures were authored for this project. Tests invoke system tools as subprocesses. No third-party binary or test dataset is distributed.

### V2 and V3

A mixed collection of valid and malformed inputs now reports the role, path and reason for each unreadable release or candidate. An incomplete collection cannot publish half a shelf. The V3 command `python shelf.py verify --shelf PATH` checks every unique member in a relocated shelf and reports missing, changed and unlisted files without requiring the original executables. It returns 0 for a clean shelf, 1 for observed differences and 2 for a malformed manifest. A two-release verification and its missing/unlisted counterexample are recorded in [the audit example](evidence/bundle-verification.json).

## 独立复验

[首次独立评审](reviews/independent.md) · [最终复验](reviews/final.md)
