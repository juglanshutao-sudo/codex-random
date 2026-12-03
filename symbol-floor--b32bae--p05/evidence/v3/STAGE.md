# V3 · 二进制包全部 ELF 的依赖见证

**需求与原始差距。** 一个 Debian 二进制包往往同时安装插件、辅助程序和库。V1 的 extract 每次读取单个 ELF，默认标签只有 basename。维护者需要找齐各个对象、指定路径、运行多次并合并清单。来自不同目录的两个 plugin.so 必须可区分。这里用两套各含三个编译对象的包目录测量完成一次输入准备所需的命令次数，不宣称分析耗时改善。

**事先验收门槛。** 每个包目录用一次 CLI 生成完整可读清单，三个安装路径都要出现在结果中；普通说明文件和软链接不应增加对象。将三个对象同时交给 dpkg-shlibdeps，比较两种库的包级结果。新 XZ 下限应落到使用新导入的确切插件；保存与重开应一致。截断的 ELF 应使整个扫描失败，保留上次清单。

**实际改动。** 新增 extract-package，确定性遍历已构建的包树，识别有动态符号表的 ELF，每个引用带安装路径；既有 compare 和单 ELF 入口保持兼容。用 zlib 及 liblzma 进行包级实测。一套中只有 archive/plugin.so 多引用了 lzma_filters_free。脚本在临时目录中实际编译、提取并与 dpkg 比较，架构为 amd64。

| 每版输入准备 | 受评 V1 | V3 |
|---|---:|---:|
| CLI 提取调用 | 3 | 1 |
| 显式清单合并 | 1 | 0 |
| 带完整安装路径的对象 | 3（手工标注） | 3 |
| 旧包 / 新包导入数 | 3 / 4 | 3 / 4 |

2026-12-03 先在尚未改动的受评 V1 运行 `python3 -B scripts/package_replay.py --baseline`，两次尝试目录入口均退出 2，随后落实原有逐文件加标签并合并的流程。[原始 V1 运行](before.txt)

V3 运行 `python3 -B scripts/package_replay.py --reports evidence/v3`。旧包为 liblzma5 (>= 5.1.1alpha+20110809) 与 zlib1g (>= 1:1.2.0)；新包仅 liblzma5 增至 5.4.0，最高责任符号位于 usr/lib/archive/plugin.so，指向 xz.symbols 第 51 行。两侧均完整且与对应整包的 dpkg-shlibdeps 相等，JSON 重开逐字节再现文本。dpkg 在临时构建目录发出的路径警告保留在原始结果。19 项测试包含损坏文件、空树、同名路径、链接目录与不可遍历的特殊文件、源 ELF 硬链接冲突。[环境与工具输出](after.txt) · [整包报告](package.json) · [测试](tests.txt) · [原 zlib 回归](zlib.txt)

使用另一修订的 CLI 重现基线时，运行 `python3 -B scripts/package_replay.py --baseline --cli /path/to/V1/floor.py`。脚本使用本机 gcc、运行时 liblzma.so.5 和安装包符号表，源文件内只声明实际链接的公开函数。本次未跨架构编译。扫描跳过无动态符号表的对象，未扩展符号模式或 DT_NEEDED-only 的推断范围。V3 仍待独立复验。
