# P05 · 符号依赖下限产品评审

**判定：依赖归因通过，导出路径冲突须修订。** 维护者可以从真实 ELF 查到提升下限的具体导入和快照行。两个导出指向同一文件时，CLI 成功退出却生成无法重开的 JSON。若误把左场景用作输出，场景本身会被覆盖。

非作者独立实测于 2026-12-03。评审对象是 V1，提交 `ba83e221ecc55c263254053181c03163147c4b0f`，项目树 `d0bf6df213f4590dd71099601d5487df6f59bb48`。以 `git archive <提交>:symbol-floor--b32bae--p05` 导出到新临时目录；任务依据是同提交的 `briefs/P05.md`。下列命令均在导出物中执行。环境为 Debian amd64、Python 3.12.14、dpkg/dpkg-dev 1.22.22、binutils 2.44-3。

## 维护者能查到什么

`python3 -B -m unittest discover -s tests -v` 通过 11 个测试。用 `python3 -B scripts/verify.py` 重新编译 zlib 的两个消费者。新跑的 dpkg-shlibdeps 与本项目分别得出旧 `zlib1g (>= 1:1.2.0)` 和新 `zlib1g (>= 1:1.2.13.dfsg)`。另跑下列架构负例，左侧为 `partial`，唯一未决为 `architecture_excluded / fast`，右侧为 `complete`，进程退出 2，仍保留可用结果。

```sh
python3 -B floor.py compare fixtures/architectures/arm64-missing.json fixtures/architectures/amd64.json --json partial.json
```

为检验工具能否接手另一个库，用本机 `liblzma5:amd64 5.8.1-1+deb13u2` 的安装包符号表和两个新编译的消费者做交叉核对。旧源文件如下，新文件增加 `extern void lzma_filters_free(void *, const void *);`，将函数体换成 `const char *sample(void *p) { lzma_filters_free(p, 0); return lzma_version_string(); }`。下面给出复跑用的主要命令，场景清单均使用 `architecture=amd64`、`snapshot=xz.symbols`、`manifest=<side>.refs.json`、`name=<side>`、`build_floors={}`。

```c
extern const char *lzma_version_string(void);
const char *sample(void) { return lzma_version_string(); }
```

```sh
mkdir -p reviewed/debian/floor-replay/usr/lib
cp fixtures/zlib/control reviewed/debian/control
cp /var/lib/dpkg/info/liblzma5:amd64.symbols reviewed/xz.symbols
cd reviewed
# 在此放置上述 old.c、next.c 和两份场景 JSON
for side in old next; do
  obj="debian/floor-replay/usr/lib/$side.so"
  cc -shared -nostdlib -fPIC "$side.c" -o "$obj" -l:liblzma.so.5
  dpkg-shlibdeps -O "$obj"
  python3 -B ../floor.py extract "$obj" -o "$side.refs.json"
done
python3 -B ../floor.py compare old.json next.json --json report.json --text report.txt
python3 -B ../floor.py render report.json > reopen.txt
cmp reopen.txt report.txt
```

| 场景 | dpkg-shlibdeps 与本工具的原值 | 本工具的责任见证 |
|---|---|---|
| 旧 | `liblzma5 (>= 5.1.1alpha+20110809)` | `old.so → liblzma.so.5 lzma_version_string@XZ_5.0`，xz.symbols 第 127 行 |
| 新 | `liblzma5 (>= 5.4.0)` | `next.so → liblzma.so.5 lzma_filters_free@XZ_5.4`，第 51 行 |

两个实景均为 `complete`，导出分用两个路径时 `cmp` 退出 0。dpkg-shlibdeps 同时提示测试二进制的打包安装位置；两个依赖值均由该命令现场产生。源码中 `elf_refs.parse` 将 ABI 名和版本索引一起映射到 SONAME，`evaluate` 对已匹配引用按 Debian 包版本聚合。这支持上述已知引用的归因。本次真实编译限 amd64，arm64 用的是项目合成输入。工具的已知引用下限仍有别于完整打包过程，原 README 已列出库搜索和 shlibs 回退等范围。[dpkg-shlibdeps 手册](https://manpages.debian.org/trixie/dpkg-dev/dpkg-shlibdeps.1.en.html)

## 可复现的导出失败

以下命令只在临时副本运行。

```sh
python3 -B ../floor.py compare old.json next.json --json same.out --text same.out
python3 -B ../floor.py render same.out
cp old.json scenario-copy.json
python3 -B ../floor.py compare scenario-copy.json next.json --json scenario-copy.json
python3 -B ../floor.py compare scenario-copy.json next.json
```

第一条返回 0，第二条返回 1 并输出 `symbol-floor: Expecting value: line 1 column 1 (char 0)`。后两条先返回 0，再返回 1 并输出 `symbol-floor: scenario-copy.json: expected name, architecture, snapshot, manifest`。该场景副本的 SHA-256 从 `c5023fc84e8a40c60bcb3e39c9dac62885f9921195cb9911ac84aac0486976f8` 变成 `b435d5b808793cf992dd99ff7cf9ea5fca17d29dc9effe31a166e6bb141e72f4`。

`floor.main` 先保存 JSON、后保存文本；`save` 每次独立替换目标。应在开始写入前识别输出之间、输出与读取文件之间的路径冲突，保留现有输入与报告。**复验标准**为两种冲突均返回非零并指出相冲突的参数，已有文件逐字节保留，原场景仍可重跑。独立输出、缺引用场景及上述两个库的归因结果应继续通过。
