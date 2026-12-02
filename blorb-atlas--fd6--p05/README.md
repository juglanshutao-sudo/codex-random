# Blorb Atlas · 交互小说资源预检

打包人员拿到一个游戏调用（例如播放 3 号声音），可以从资源索引的原始记录追到文件中的块头、载荷和填充。一次扫描也会显示封面引用链、共享物理块的编号和格式问题。离线运行，Python 3.10 及以上，无第三方依赖。

## 三十秒复现

在本目录执行：

```sh
python3 atlas.py examples/tide-bell.zblorb
python3 atlas.py examples/tide-bell.zblorb --lookup Snd 3
python3 atlas.py examples/misbound.zblorb --lookup Snd 3 --json
```

前两条命令成功。第三条演示发行包的打包错误，预期退出码为 1。两份样本都由本项目生成，源码和二进制可按 MIT 许可证重新分发。使用自己的包时替换文件名即可。JSON 输出可通过 shell 重定向存作检查回执。

**如何读一张回执。** 在好包中，`'Snd ' 3` 的 RIdx 行位于 72，存放起点的四字节字段位于 80，字段值 1552 恰好落在 `FORM/AIFF` 块头。坏包中只有这个字段的值变成 1560。那里已经是 AIFF 载荷，文件偏移 1552 才是外层索引应使用的值。重新生成打包索引后再次执行查询。原始输入以只读模式打开。[完整目录](evidence/catalog.txt) · [坏包的 JSON 回执](evidence/misbound.json)

**拿到可播放的铃声。** 在一个可写目录中选择新文件名，运行：

```sh
python3 atlas.py examples/tide-bell.zblorb --lookup Snd 3 --export bell.aiff --json
```

回执记录原包区间 [1552, 7206)、5654 字节和 SHA-256；生成的 AIFF 可交给音频播放器或解码器。封面、故事程序和文本也可按资源号导出。AIFF 从嵌套 FORM 块头起复制，普通资源从载荷起复制，二者均排除外部填充。这里的 PNG、AIFF、Z5 及文本文件逐字节匹配维护者 blorbtool 的导出结果。[四种文件的哈希与媒体识别](evidence/v3-exports.json)

**封面和别名。** 封面块位于 7246，其内容是图片号 7，经 RIdx 行 60 找到偏移 1306 的 PNG。图片号 3 和 9 共享偏移 1290 的同一个占位矩形，归档检查认可这两个资源。封面引用占位矩形则会失败。所有偏移都是从文件起点计算的十进制字节，区间形如 `[起点, 终点)`，块序号从 0 开始。

## 命令约定

| 调用或字段 | 含义 |
| --- | --- |
| `python3 atlas.py FILE` | 整包的物理块、逻辑目录、别名、封面和诊断。 |
| `--lookup USAGE NUMBER` | 重现一个区分大小写的资源键。支持 Exec、Pict、Snd、Data 和可打印的扩展用途。命令自动补足四字节标签的尾空格。 |
| `--lookup USAGE NUMBER --export NEW_FILE` | 保存已核实资源的原生字节。先通过整包检查，且目标键须唯一、已知并可定位。目标文件名由调用者指定。 |
| `--json` | 输出带 schema 版本的 JSON。查询返回所有冲突行，附整包诊断。 |
| `status` | resolved 已定位且类型相容，invalid 错误，ambiguous 索引冲突，unknown 扩展类型待确认，missing 找不到该键，unavailable 索引本身不可用。 |
| 退出码 | 0 已完成目录检查或查询成功。目录可能含扩展警告。1 整包存在错误，即使所查键有效也会返回 1。2 参数或文件 I/O 错误。3 包内没有已知错误，但所查键缺失或需要外部解释。 |

底层先按大端长度和偶数对齐建立完整物理块表，再解析位于首位且唯一的 RIdx。长度错误时停止推测后续物理边界。索引落点查询通过二分搜索区分头部、载荷、填充、FORM 范围外、文件外和损坏后未能验证的区域。对未知扩展给出警告。未索引的元数据保留在物理表中。

## 发行包和验证

`examples/tide-bell.zblorb` 是可以运行的 Z-machine V5 灯塔短篇。按 S 敲响灯钟，其余键选择等待。两条结局在 Frotz 2.55 的文本接口实跑，结果见[敲钟](evidence/frotz-ring.txt)和[等待](evidence/frotz-wait.txt)。音效由支持声音的解释器触发。文本接口可验证剧情分支，音频播放体验尚未经听测。封面是原创 48×48 PNG，铃声是 8 kHz 单声道 AIFF，故事、码表、像素、采样和打包逻辑都在[样本生成器](examples/build.py)里。

```sh
python3 examples/build.py --out /tmp/blorb-tide-demo
cmp examples/tide-bell.zblorb /tmp/blorb-tide-demo/tide-bell.zblorb
python3 evidence/v0_probe.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
```

**运行入口。** 单独的图片或声音资源包可以没有 Exec 项。若索引含有任何 Exec 项，却缺少标准启动键 Exec 0，则包检查失败。单键回执会保留可定位的物理行，同时给出整包错误和退出码 1。有 Exec 0 的多版本包可查询其他可执行项，附带兼容性警告。

**导出目的地。** 目标须为尚未占用的路径，所在文件系统支持硬链接。导出先把所选区间分段写入同目录临时文件，再以硬链接发布；并发导出到同一路径只会有一次成功。写入故障或检测到输入在读取期间改变时，返回 I/O 错误并清理临时副本。异常断电或强制终止可能留下以 `.blorb-atlas-` 开头的临时文件。

**检查边界。** 此工具检查索引寻址、已知用途与类型以及 Fspc。它不解码媒体、不执行故事，不验证完整 Z-machine、AIFF 或 PNG 内容。ADRIFT 的扩展媒体可能提示 unknown，外层 FORM 长度严格执行。单次检查最多 100,000 个物理块、100,000 条索引记录；超限会给出诊断。扫描通过 seek 跳过媒体载荷，输出规模随目录增长。

设计参照和实测差距见[设计](DESIGN.md)与[迭代记录](ITERATIONS.md)。代码、故事及生成的示例素材见[MIT 许可证](LICENSE)。
