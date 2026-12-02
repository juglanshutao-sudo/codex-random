# Ogg Stitch

对一份本地 Ogg 归档，找出每个逻辑包在原文件里占用哪些字节，判断丢页后哪些片段仍可独立提取。适用于媒体归档复核、编码器写页调试。只需 Python 3.10+ 标准库。输入应为检查期间保持稳定的普通文件。

## 三步体验

在本目录运行以下命令。第一步列出样例的两条链、三条逻辑流和九个包。第二步以 JSON 保留页标志、分段表、CRC 和逐包归属。第三步导出跨两页的 510 字节包，回读验证其拼接顺序。指定的输出文件会被原子替换。

```sh
python3 -B ogg_stitch.py inspect examples/interleaved.ogg
python3 -B ogg_stitch.py inspect examples/interleaved.ogg --json -o trace.json
python3 -B ogg_stitch.py extract examples/interleaved.ogg 0/17/2 -o packet.bin
python3 -c "from pathlib import Path; b=Path('packet.bin').read_bytes(); assert b == b'Z'*255 + b'Q'*255; print(len(b))"
```

样例中的包 `0/17/1` 有 255 字节，数据在区间 `[86,341)`，终止它的零长度段却在物理偏移 375 的另一页。另一轨的 `0/34/1` 仅含一个零长度段，导出得到空文件。交错页面属于哪个包，由链、轨道及分段表共同决定。[完整样例输出](evidence/intact.txt) · [两段可播放的 Opus 正弦音](examples/two-tones.opus)

## 检查损坏样本

```sh
python3 -B ogg_stitch.py inspect examples/damaged.ogg
python3 -B ogg_stitch.py extract examples/damaged.ogg 0/17/2 -o packet.bin
python3 -B ogg_stitch.py extract examples/damaged.ogg 0/17/3 -o tail.bin
```

第一条返回 1。偏移 375 的页 CRC 失配，紧随其后的伪页也未通过，扫描在偏移 690 恢复。该轨从序号 1 跳到 3，下一页开头声称承接一个包，其前半已经丢失。第二条返回 2 并保留原输出。第三条返回 0，因为页内下一包已有明确的首尾边界，导出内容为三个字节 `end`。另一个样例直接删除一整页，只会触发逻辑序号和续包诊断。[损坏样例输出](evidence/damaged.txt) · [丢页样例](examples/missing-page.ogg)

## 字段与判读

| 字段 | 含义 |
|---|---|
| `id` | 十进制的链号/流 serial/该流观测记录序号，链号和记录序号从 0 起。出现缺段后，观测号不代表原始码流中的包序号。 |
| `pages[].offset, body, end` | CRC 核验通过的物理页起点、正文起点、开区间右端。页标志 1、2、4 分别表示续包、BOS、EOS。顺序冲突的已验页标为 `accepted=false`。 |
| `spans` | 每项对应一页上的连续源字节，`[start,end)` 从文件起点计；`lace_first` 和 `lace_last` 是页内从 0 数起的闭区间。零长度终止段也保留来源。 |
| `status, reasons, end_page` | `intact` 有确定的起止边界；`fragment` 含可见的字节及缺失原因。未见终止段时 `end_page` 为 null。 |
| `granule_raw, last_terminated` | 页头原始有符号 64 位值，以及页内最后一个由分段表终止的记录。通常没有包结束时值为 −1。空白 EOS 页允许带位置信息。 |
| `packets[].granule` | 仅把有效页末位置分配给该页最后一个终止记录。其他记录为 null。单位需查看具体 codec 映射。 |
| `issues` | 包含物理偏移、故障码和可确定的流/序号。重新同步记录注明跳过区间、恢复位置及搜索是否触及上限。 |

`inspect` 返回 0 表示本工具检查的规则通过，1 表示报告中有诊断。参数、I/O 及提取错误返回 2。每处失步默认向前查找 1 MiB，最多尝试 256 个额外候选页；`--resync-limit N` 调整字节距离，0 可禁用向前恢复。超限后停止本次文件检查并在报告中标明。原文件使用只读映射，页和包的索引随记录数量占用内存。提取时逐段写入同目录临时文件，成功关闭后替换目标。

## 检查范围与参照

- RFC 3533 第 4、6 节给出分组、串接、页字段及校验语义。本工具以所有当前轨的 EOS 后出现 BOS 作为新链边界，检查重复 serial、BOS/EOS 缺失、BOS 布局及顺序。链边界本身遗失时，只报告可见的冲突。[RFC 3533](https://www.rfc-editor.org/rfc/rfc3533.html)
- Xiph framing 将 255 字节的段视为仍待后续段，长度 0 可终止整数倍长包，也可独立成包。本工具增加逐包半开字节范围，并在断点前后各保留片段。[Xiph framing](https://xiph.org/ogg/doc/framing.html) · [多流页面排列](https://xiph.org/ogg/doc/ogg-multiplex.html)
- oggz-validate 的公开手册展示了归档批处理的实际检查项和退出码。本工具聚焦单文件，检查同一轨上的 granule 退回、缺失值、空白 EOS 特例和包边界；Theora 等 codec 专属头和时间换算超出范围。调研阅读手册，本机对照实际运行 libogg 和 FFprobe。[oggz-validate 手册](https://manpages.debian.org/testing/oggz-tools/oggz-validate.1.en.html)
- libogg 提供页与包的成熟解封装实现；FFprobe 提供编码器样本的独立音频包哈希。正式 CLI 无需二者，测试使用共享库的公开 1.x ABI。CRC 核验仅用于容器损坏排查，无法证明文件来源或解码后的音质。[libogg API](https://xiph.org/ogg/doc/libogg/reference.html) · [FFprobe](https://ffmpeg.org/ffprobe.html)

## 复现与版本

```sh
python3 -B examples/make_fixture.py
python3 -B examples/make_opus.py
python3 -B tests/v0.py
python3 -B tests/verify.py
```

合成 Ogg 页由本项目按位计算 CRC 并构造，无需下载样本。真实录音样例来自 FFmpeg 的 440 Hz、660 Hz 测试音和 libopus，每段 0.10 秒。重制需要 FFmpeg 的 libopus 编码器，跨版本编码字节可能不同。核心测试独立读回仓库样例，逐包与 libogg 对照，并比较 FFprobe 输出的 SHA-256。[版本实验记录](evidence/versions.md) · [V0 实际输出](evidence/v0.txt) · [V1 八组检验](evidence/v1.txt)

V2 复验时发现，物理层某个坏页可能只属于另一条逻辑轨。现在先保留各轨待续片段，等同一 serial 的下一张 CRC 通过页，以序号与 continuation 判定能否接续。确认序号缺失时仍拒绝跨断点拼接。

### 重分页后比对逻辑内容

`python3 compare_packets.py before.ogg after.ogg` 对完整容器按链及逻辑流初次出现次序配对，逐包重新拼接物理范围，计算长度和 SHA-256。它允许 serial 重编号、页边界和轨间交错位置改变，要求每条链中逻辑流的出现顺序一致。返回首个不同包、两端的 serial 和摘要。相同为退出 0，内容不同为 1，输入损坏或无法读取为 2。这里核对的是完整压缩包字节（含原始编解码器头），不会比较采样后波形或各页时间。真实双链 Opus 示例有 16 个包可比对，另有重分页、改一个包和截断的独立测试。[示例输出](evidence/opus-comparison.json) · [十组测试](evidence/v3-tests.txt)

[独立初审、修正及冻结版本复验](docs/reviews/README.md)
