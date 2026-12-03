# P05 · V4 终审

**独立通过。** 同一份部分截断的真实插件现在使包扫描退出 1、指明文件，并保全先前的清单。还原插件后，原依赖下限和三条引用均可重现。正常静态对象仍按文档处理。

本次非作者复验于 2026-12-03 使用 `git archive a5ea3262b21d12614725aacc66f98b1d4387a129:symbol-floor--b32bae--p05` 导出到独立临时目录。冻结项目树 `2ed25af70084ca5529916206ac8735aa8fc5a1e5`。环境为 Debian amd64、Python 3.12.14、GNU binutils 2.44-3、dpkg-dev 1.22.22，沿用初审自行编译的 liblzma5 5.8.1-1+deb13u2 消费者。

## V3 失败样本的修复与恢复

取旧消费者为 `damaged/usr/lib/one/plugin.so`，高下限消费者为 `damaged/usr/lib/two/plugin.so`；`intact.so` 代表后者的一份完整备份。两个文件同名，后者多调用 `lzma_filters_free@XZ_5.4`。以下为按本次步骤可重放的命令。

```sh
python3 -B floor.py extract-package damaged -o retained.refs.json
cp retained.refs.json known-good.refs.json
truncate -s 2048 damaged/usr/lib/two/plugin.so
readelf --dyn-syms --wide damaged/usr/lib/two/plugin.so
python3 -B floor.py extract-package damaged -o retained.refs.json
cmp retained.refs.json known-good.refs.json
cp intact.so damaged/usr/lib/two/plugin.so
python3 -B floor.py extract-package damaged -o retained.refs.json
cmp retained.refs.json known-good.refs.json
```

| 条件 | 工具实测 | 原清单或依赖 |
|---|---|---|
| 两个完好的 ELF | 退出 0，`2 dynamic ELF objects, 3 imported references` | 下限 `liblzma5 (>= 5.4.0)`，见证为 two/plugin.so |
| 高下限插件只剩头 2048 字节 | 原生 readelf 仍退出 0 并报告段超出文件。产品退出 **1**，打印 `damaged/usr/lib/two/plugin.so: readelf: Error: Reading 1152 bytes extends past end of file for section headers` 和动态段错误 | `cmp` 退出 0，清单完整 |
| 从原始备份恢复插件 | 退出 0，同为 2 个动态对象、3 条引用 | `cmp` 再次退出 0；以原、恢复两清单运行 compare，均为 complete、最低 5.4.0；render 与文本导出一致 |

原清单、拒绝坏包后的清单、还原重跑后的清单，三者 SHA-256 均为 `ecf2a387f13eaf8ca54cf2cbc38f3c14d8f30b435556d1d9077d97bc1b3d7791`。源码的 `elf_refs.read_table` 现在会处理 GNU readelf 写至 stderr 的错误诊断。

## 静态对象、正常整包及 V1 回归

另用 `cc -c fixtures/zlib/consumer.c -o plugin.o` 产生 ELF64 可重定位对象，并用 `cc -nostdlib -static tiny.c -o tiny`（源文件仅定义 `void _start(void) { for (;;) {} }`）制成 ELF64 静态可执行文件。将两者放进完好的两插件包，仍得 2 个动态对象、3 个引用，清单逐字节相同。包目录只含 .o 和 tiny 时返回 1，消息为 `no ELF dynamic symbol tables in package tree static`，预存目标完整。

`python3 -B -m unittest discover -s tests -v` 通过 20 项。`python3 -B scripts/package_replay.py` 将两套真实编译的三 ELF 包与各自的 dpkg-shlibdeps 核对，两边包依赖均相等。新包从 usr/lib/archive/plugin.so 的 lzma_filters_free 归因到 xz.symbols 第 51 行，导出重开一致。`python3 -B scripts/verify.py` 的旧、新 zlib1g 下限分别匹配 `1:1.2.0` 与 `1:1.2.13.dfsg`。初审的同目的 JSON／文本和 JSON 覆盖左场景两种冲突，再测均返回 1；两个被保护文件仍保持 `c5023fc84e8a40c60bcb3e39c9dac62885f9921195cb9911ac84aac0486976f8`。

通过范围为构建已经完成的目录、可用 GNU 工具和已支持的 Debian symbols 子集。真实编译限 amd64，其他架构使用场景输入。包目录在扫描时被并发写入、缺少可确定提供者、完整发行打包链与包数据库解析，均超出本次终审的结论。
