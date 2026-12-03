# 符号依赖下限校样 · Symbol Floor

重建 Debian 软件后，某架构的包依赖从哪个版本开始变高了？维护者可以把两边的库符号快照、消费者导入清单和构建下限交给此命令行工具，查到责任符号所在二进制和维护者文件行，再决定是否接受这次变更。

真实示例中，两个对象都导入 libz.so.1。旧对象只用 compressBound，包下限为 **1:1.2.0**。新对象再用 crc32_combine_gen，包下限变为 **1:1.2.13.dfsg**。后者的 ELF ABI 名为 ZLIB_1.2.12，其 Debian 最低版本来自安装包符号表第 27 行。两次结果均与本机 dpkg-shlibdeps 的独立输出相同。[演示报告](evidence/v1/zlib.txt) · [dpkg 原始输出](evidence/v0)

## 从演示到自己的对比

在此目录运行。读取已存报告仅需 Python 3.9+（Python 3.12 已测）。重新比较需要 Debian 的 dpkg、dpkg-dev。直接提取 ELF 还需要 GNU binutils。重新编译真实示例还需要 gcc、zlib1g-dev 及提供 dpkg Perl 模块的 libdpkg-perl。无第三方 Python 包。

```sh
python3 floor.py compare fixtures/zlib/old.json fixtures/zlib/next.json \
  --json /tmp/floor.json --text /tmp/floor.txt
python3 floor.py render /tmp/floor.json
python3 floor.py compare fixtures/architectures/arm64.json fixtures/architectures/amd64.json
```

1. 给两个场景各准备一份 JSON。下例选用已安装的 Debian 二进制包符号文件，也可以提供源码模板。路径相对该场景 JSON 所在目录。一个快照可包含多个 SONAME 或引用子文件。
2. 若手头有 ELF，运行 `python3 floor.py extract ./旧二进制 --label usr/bin/myapp -o old.refs.json`。为新二进制重复此步。对整个二进制包可用下方的 extract-package 命令，一次保留全部动态对象的安装路径。
3. 把两份场景路径依次传给 compare。L/R 代表你传入的左、右场景；每行“环境/快照/清单”指出这格各用了哪一边的数据。环境固定架构与构建下限。两环境相同只做四格，环境有差别则各做四格。
4. 先读两侧实景结果，然后看逐因素变化。固定清单、只换快照能定位最低版本表的变动；固定快照、只换清单能识别新导入。即使构建下限盖过符号变化，报告也列出独立的 symbol_floor。沿 source 行号及 includes 追到源模板。保存的 JSON 含全部匹配、未决项和各格见证，复制到另一台机器用 render 即可离线重开。

```json
{
  "name": "before",
  "architecture": "amd64",
  "snapshot": "zlib.symbols",
  "manifest": "old.refs.json",
  "build_floors": {}
}
```

清单中的每个记录需要 binary、soname、symbol、abi、binding。未版本化的 ABI 用 `Base` 表示。提供者未定时 soname 填 null。只有实际版本需求索引、导出检查或维护者掌握的显式映射足以支持归属时，才填写具体 SONAME。如下即是一个有效的手写清单。

```json
[{"binary":"usr/bin/myapp","soname":"libz.so.1","symbol":"compressBound","abi":"ZLIB_1.2.0","binding":"strong"}]
```

`build_floors` 表示维护者已经按场景解析好的构建依赖最低版本，如 `{"libfloor-dev":"1:2.0-1"}`。值是控制文件声明的有效下限，输入实际安装的开发包版本会高估依赖。空对象表示已查过且没有适用下限。null 或省略表示尚无构建资料；符号表声明 Build-Depends-Package(s) 时，该结果标为 partial。复数元数据优先。多个适用项取 Debian 版本序的最大值，所有并列责任项保留。

## 从包安装目录生成消费清单

构建目录中既有主程序又有插件时，将同一个二进制包的暂存目录交给 `extract-package`。例如在 debhelper 构建完成后，从项目目录运行下面的命令，按需要替换 dpkg 构建树路径。

```sh
python3 floor.py extract-package ../build-old/debian/myapp -o /tmp/old.refs.json
python3 floor.py extract-package ../build-new/debian/myapp -o /tmp/next.refs.json
python3 -B scripts/package_replay.py
```

命令递归枚举普通文件，识别 ELF 魔数，读取有动态符号表的对象。输出是 compare 已支持的 JSON 清单，每个 binary 使用相对安装路径；stderr 同时给出对象数与引用数。在包目录外保存清单。静态及可重定位对象若没有动态符号表会跳过，链接、FIFO 与普通文本也会跳过。发现损坏的 ELF、不可读文件或完全没有动态对象时返回 1，保留旧清单。扫描过程中需使用构建已完成的目录。未版本化引用仍须按原流程补充提供者。

随附两版暂存包各含三个真实编译的 ELF，包括两个目录中同名的 plugin.so。旧流程每版逐个提取三次，再手工合并；包级入口每版一次完成。对三个 ELF 一起运行 dpkg-shlibdeps，得到的新旧 liblzma5 下限分别为 5.4.0 和 5.1.1alpha+20110809。新版本中只有 usr/lib/archive/plugin.so 的 lzma_filters_free@XZ_5.4 达到上限；zlib1g 保持 1:1.2.0。构建复验需要可链接的 liblzma.so.5、zlib1g-dev、gcc、binutils、dpkg-dev。本项目仅引用该 Debian 包的版本与实测符号数据；复验时从本机读取安装表。环境、表的哈希、三个 ELF 的包级结果与导出报告见 [V3 实测](evidence/v3/after.txt) 和 [完整包报告](evidence/v3/package.txt)。

## 导出前的路径保护

compare 会检查 JSON、文本、左右场景、清单、主快照与嵌套 include 的路径。extract 的源 ELF 和 extract-package 扫描的输入也参与检查。冲突会打印两个对应参数和路径，返回 1。已存在文件按设备号与 inode 识别，未创建的路径按归一化绝对位置识别，可检出路径别名及软硬链接。JSON 与文本写入各自目标目录的临时文件，两者都准备好才开始替换。目标已有独立普通文件时可以正常更新；两个目的地需支持同目录原子重命名，已有输出的目录还需支持硬链接备份。正常运行时后一次替换若失败，会恢复先前输出；系统阻止恢复时错误信息给出旧副本位置。跨文件提交期间遭遇断电、进程被强杀或另一个程序同时修改同一目的地时，没有跨路径事务保证。

## 两个需要证据的环节

**提供者和架构。** 用 GNU readelf 的动态 UND 记录与 .gnu.version_r 按“版本索引＋ABI 名”关联。只凭 ABI 名无法区分两个提供者。未版本化、缺索引或冲突会保留未知提供者；补充可靠映射后可以重新运行。`(optional)` 是库端维护标签。消费者强引用架构已排除的 optional 行，结果仍为 partial，JSON 中可看到被排除行和原始标签。已解析的弱引用参与聚合，未解析的弱引用单列为提示。

**下限与归因。** 同一 SONAME 与符号名可因快照或架构而映射到不同的 Debian 版本。版本合法性、版本比较、架构通配分别使用系统 dpkg 和 dpkg-architecture；epoch、预发布波浪号、修订号、等价版本均走 Debian 本身的规则。对每个包先求符号下限，再比较已选构建下限，保留所有并列见证。Python 标准库处理报告和可重现实验，避免复制 dpkg 的排序算法。

合成示例中，arm64 的 base 从 A 到 B 单独上调至 1:1.4-1；amd64 同时使用 fast 与 twin，两者并列给出 1:2.0-1。libfloor-tools 随后将包下限抬到 2:0.1-1。把 amd64 清单移入 arm64，会逐条列出 fast 的强引用缺失。两个架构的符号投影均与本机 Dpkg::Shlibs::SymbolFile 的输出核对。此处的 arm64 数据是合成清单，真实编译和 dpkg-shlibdeps 对照在 amd64 完成。[架构对照](evidence/v1/architectures.txt) · [未决示例](evidence/v1/partial.txt)

## 支持范围与恢复

- 读取单包 `pkg #MINVER#` 依赖模板、以 `|` 开头的同类替代模板及非负模板编号。符号名支持普通 ELF 标识及 @Base 或显式 ABI 名。支持嵌套的本地 `#include "file"`、optional、arch 正列表或全否定列表及 Debian 架构通配。include 局限在入口快照目录树内。文件行号相对快照目录。
- 复合依赖模板、带标签的 include、C++ 引号名、regex、symver、arch-bits/arch-endian、混合正负架构列表等超出子集，给出文件行与诊断。快照整体出现未知语法时保守标记 partial。可使用 dpkg-gensymbols 已为目标架构展开的普通二进制包表重试。快照由上传者指明对应架构；若为分架构的二进制包表，跨架构格仅表示把给定表当作输入的反事实推算。
- 范围为“已提供的消费者导入”决定的下限。工具不遍历 DT_NEEDED-only 库，也不执行 dpkg-shlibdeps 的库搜索、shlibs 回退、替代模板附带的默认库依赖、包数据库优先级或完整 control/profile 求解。零导入清单只会产生空包结果。complete 指本次所给引用在此模型内已解析。一份发布用 Depends 仍须由真实打包环境生成。
- 对缺库、缺符号、未知模板号，保留成功解析的下限。实景任一侧为 partial 时返回 2，并照常输出报告；只有反事实格为 partial 时返回 0。不可读文件、损坏 JSON 或错误场景返回 1。补齐输入，用相同命令重试。可独立复查 [错误与恢复测试](tests/test_floor.py)。

## 验收与复现

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
PYTHONDONTWRITEBYTECODE=1 python3 scripts/verify.py
python3 -B scripts/check_paths.py
python3 -B scripts/package_replay.py
scripts/capture.sh /tmp/floor-dpkg-raw
```

verify.py 在临时目录重新编译两份真实对象、提取 ELF、生成场景和报告，逐包与新运行的 dpkg-shlibdeps 比对，并验证导出重开一致。capture.sh 保留真实的 readelf 表、符号快照及版本记录；若要保留临时 ELF，设置 CAPTURE_ELF=1。阶段变更与结果见 [V0](evidence/v0/STAGE.md) 、[V1](evidence/v1/STAGE.md)、[V2 修复](evidence/v2/STAGE.md) 和 [V3 包级复验](evidence/v3/STAGE.md)。

## 参照、许可与作者

- Debian Policy §8.6 给出包间共享库依赖的维护背景。实查本机 dpkg-shlibdeps 1.22.22 的动态引用、构建下限与聚合流程，并用其可执行文件产生两份独立基准。工具在此基础上加了见证和交叉回放。[Policy §8.6](https://www.debian.org/doc/debian-policy/ch-sharedlibs.html#dependencies-between-the-library-and-other-packages) · [dpkg-shlibdeps](https://manpages.debian.org/trixie/dpkg-dev/dpkg-shlibdeps.1.en.html)
- deb-src-symbols 描述架构与 optional 标签、include、模板和模式。对照本机 Dpkg::Shlibs::Symbol/File 实现及真实架构投影，选择可保留精确源行的字面子集。[deb-src-symbols(5)](https://manpages.debian.org/trixie/dpkg-dev/deb-src-symbols.5.en.html)
- Debian zlib 的源码维护表拆分通用与额外行。真实演示使用本机 zlib1g:amd64 1:1.3.dfsg+really1.3.1-1+deb13u1 的已展开二进制包表，直接核查 compressBound、crc32_combine_gen 所在行与上游 ABI 的区别。下列 Debian 源码链接提供较早版本维护表的阅读参照。[维护入口](https://sources.debian.org/src/zlib/1%3A1.2.13.dfsg-1/debian/zlib1g.symbols/) · [核心表](https://sources.debian.org/src/zlib/1%3A1.2.13.dfsg-1/debian/zlib-core.symbols/) · [上游版本表](https://sources.debian.org/src/zlib/1%3A1.2.13.dfsg-1/zlib.map/)

作者为本批 P05 项目负责人（Codex）。编译样例和架构样例为本项目编写；真实 zlib 符号快照按 Debian 包 debian/* 标注的 Zlib 许可收录，版权归 Mark Brown 等原作者。[随附许可](fixtures/zlib/COPYRIGHT.debian) GNU binutils、GCC 与 dpkg 为外部系统工具，项目未打包它们的程序或源码。


### 损坏的包输入

GNU readelf 有时打印读取错误但退出 0。整包提取遇到这类诊断、或存在动态段却无法读取动态符号节时，会报告具体对象并保留已有清单。可从原包重新解压后重试。普通静态对象和已有可读动态符号的包仍按上文处理。[V4 回归](evidence/v4/STAGE.md)

## 独立验收

独立实跑两个同名动态插件，定位到抬高 liblzma5 下限的插件及快照第 51 行；截断该对象后工具拒绝提取并保留原清单。 [复验记录与受审版本](../_lab/batches/20261202-b32bae84e856/reviews/P05/README.md)
