# 跨块合字

把 `["A", "́"]` 的两块分别转成 NFC 再拼接，会得到两个码点 U+0041 U+0301。把这两块依次交给跨块合字，会得到一个码点 U+00C1（Á）。当索引建立与查询采用不同读块大小时，后者可以维持相同的 UTF-8 键。本工具提供 Python 流式接口、UTF-8 过滤器和逐块诊断命令，内置 Unicode 17.0.0 数据，支持离线运行。

## 直接运行

在本目录使用 Python 3.11 或以上版本，只需要标准库。

```bash
python3 -B splice.py inspect examples/seams.json
printf '%s' '["A",[769],"x"]' | python3 -B splice.py inspect
printf 'A\n\314\201\n' | python3 -B splice.py inspect --lines
printf 'A\314\201' | python3 -B splice.py normalize --read-size 1
```

`inspect` 的 JSON 顶层为块数组，各块可以是字符串或十进制标量数组，例如 `[769]` 表示 U+0301。字符串可用 JSON 转义。`--lines` 将每一行视为一块，移除一个行末 LF 或 CRLF，保留空行和其余空白。需要将换行作为文本保存时，使用 JSON 或 `normalize`。原始过滤器保留 BOM 和换行，只输出 NFC 字节；`--read-size` 的单位是字节，允许在多字节字符内部切分。非法 UTF-8 或孤立代理值会导致命令以状态 2 退出。过滤器是流式的，此前已安全写出的内容可能已经到达下游。

## 怎样读诊断

例如 `["A",[769],"x"]` 的工作状态如下。工作尾部可以是分解态，只有安全前缀和最终输出承诺为 NFC。

| 输入块 | 本次提交 | 已安全输出前缀 | 工作尾部（码点） |
| --- | --- | --- | --- |
| A | 空 | 空 | 0041 |
| ◌́ | 空 | 空 | 0041 0301 |
| x | Á | Á | 0078 |
| 文件结束 | x | Áx | 空 |

`steps` 保留当前块、提交增量、累计安全前缀、工作尾部、尾部码点数及逐块基线。末次提交在 `flush` 中。对照 `nfc`、`nfc_codepoints` 和 `naive` 可以分辨渲染相同的字符串。`first_difference.index` 是两种结果首次不同处的输出码点下标；`streamed` 和 `naive` 给出对应码点，某一侧提前结束时为 null。两串相同则整个差异字段为 null。所有下标从零开始。

`events` 记录递归分解、实际重排、成功合成及原本可合成的组合受到阻挡的步骤。分解中的 `excluded` 表示该字符属于 Full_Composition_Exclusion。`source` 标出该单元来自哪些原始输入码点。`first_difference.input_positions` 将首次不同的流式输出追溯到输入块及块内位置，`cross_chunk_events` 引用涉及这些位置的跨块重排或合成事件。例如样本中的第一个事件合并了块 0 的 A 与块 1 的重音。相同 CCC 下的阻挡保留原顺序，事件中给出阻挡者。完整样本和真实输出分别在 [seams.json](examples/seams.json) 和 [demo.json](evidence/demo.json)。

## 接入索引管道

```python
from nfc import StreamNFC

stream = StreamNFC()
for chunk in ["ᄀ", "ᅡ", "ᆨ", "/"]:
    prefix = stream.feed(chunk)
    # 这里可以把 prefix.encode("utf-8") 追加到键或哈希。
    print(prefix.encode("utf-8").hex())  # 输入 "/" 后可提交 각
tail = stream.finish()                    # "/"
```

空块合法。`finish()` 可重复调用，第二次起返回空串。关闭后调用 `feed` 会抛出 ValueError。含非法标量的块在状态更新前被拒绝，调用方可以纠正该块并继续。一个流实例对应一条独立的文本键。

## 安全前缀的依据

1. 对每个标量先按 UnicodeData 的典范映射递归分解，Hangul 音节用算术展开为 L/V[/T]。跳过兼容分解。当前段由可选起始符及其后的非起始符构成，起始符的 CCC 为 0。
2. 遇到下一个分解后的起始符或 EOF，才按 CCC 对当前段的非起始符进行稳定排序。同 CCC 的先后次序保持。逐个尝试合成时，只在尚无已保留的非起始符，或前一保留者 CCC 更小时合成。合成成功的字符不会挡住后续字符。
3. 即使遇到 CCC 为零的字符，也要先试与上段剩下的唯一一个起始符合成。这一步支持 L+V、LV+T 以及在合成表中的孟加拉文等组合。若上段有残余非起始符，或该对无合成项，才提交整段；否则把合成结果带进新段。完整合成排除项已经从逆向合成表中删除。
4. 新起始符在完整分解序列中隔断后来的 CCC 重排。此处不能跨边界合成时，上段也不能再受后续输入影响。故每次提交都是最终 NFC 的前缀。流结束时完整处理剩余段。

此规则会保留最后一个起始符，包括某些实际可更早输出的字符。严格 NFC 的非起始符串可无限延长，例子是不断出现高 CCC，末尾才收到低 CCC。生产路径的工作空间取决于最长未提交段和单次输入块，`feed` 返回的字符串也占用空间。一段有 m 个非起始符时，稳定排序最多 O(m log m) 时间。诊断模式为复盘保存事件、每块的前缀及工作尾部，长输入应使用流式过滤器或默认关闭轨迹的 Python 接口。

## 复验与依据

```bash
python3 -B probe_v0.py
python3 -B verify.py
python3 -B benchmark.py
```

一致性程序先校验三个原始数据文件解压后的 SHA-256，再执行官方六个分部的所有 NFC 五列等式。每列的每个单切点（含首尾）还会验证两次 feed 的累计结果都是最终前缀，随后检查 flush 后的精确结果。Part 1 未列出的已分配标量逐个检查恒等性，另外枚举未分配标量和非字符。10 个代表性码点的长度 0 到 4 序列再穷举每一种分块，用独立批式控制流给出期望值。两套控制流共享相同属性表，官方五列答案来自发布方。80,000 个非起始符组成的长尾、前导组合符、CCC 为零的受阻合成、空块、严格 UTF-8 解码与失败恢复都另有实测。原始计数见 [conformance.json](evidence/conformance.json)。

性能实验比较同一 NFC 内核的整串调用、携带状态的分块调用与逐块独立调用。三种方法都把输出编码后送入 SHA-256。每个输入有按构造写出的期望结果。每种按块方法使用相同的块尺寸；整串调用作为一次性参照。表加载与输入构造在计时外，预热后轮换顺序记录三次 wall/CPU 时间，再用单独的 tracemalloc 运行记录 Python 临时分配峰值。比较 Python 进程内开销时应同时核对摘要正确性。该测量不含文件 I/O、进程启动和常驻属性表；结果随机器和负载变化。原始测量见 [benchmark.json](evidence/benchmark.json)。

### 数据与原创范围

Unicode 17.0.0 的三个文件以无损 gzip 随包保留，许可证全文见 [data/LICENSE.txt](data/LICENSE.txt)。UnicodeData 提供典范分解和 CCC，[UnicodeData.txt](https://www.unicode.org/Public/17.0.0/ucd/UnicodeData.txt)；Full_Composition_Exclusion 来自 [DerivedNormalizationProps.txt](https://www.unicode.org/Public/17.0.0/ucd/DerivedNormalizationProps.txt)；外部期望值来自 [NormalizationTest.txt](https://www.unicode.org/Public/17.0.0/ucd/NormalizationTest.txt)。

规范设计参考 UAX #15 中关于拼接、典范排序、阻挡和 Hangul 的规则。ICU 的 hasBoundaryBefore 和 normalizeSecondAndAppend 用于比对流式边界的接口语义。此项目自行实现状态机、CLI、诊断、测试与性能实验，无 ICU 运行时依赖。V0 探针单独使用宿主 Python 的旧 Unicode 数据以重现风险样例，V1 的生产逻辑与验证均加载随包的 Unicode 17 表。[UAX #15](https://www.unicode.org/reports/tr15/) · [ICU Normalizer2](https://unicode-org.github.io/icu-docs/apidoc/released/icu4c/classicu_1_1Normalizer2.html)

各轮目标、结果及剩余问题记于 [ITERATIONS.md](ITERATIONS.md)。
