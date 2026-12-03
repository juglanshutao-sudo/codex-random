# Null Spine · 从 VOTable 提取天文表列

假设一批曝光记录已经离线保存。研究者只需要源编号、各波段通量和信噪比，以便将结果交给下一步分析。一次缺测与一次确实记录了零个波段应分别输出 `null` 和 `[]`。Null Spine 按本地 VOTable 的 FIELD 声明扫描内嵌 BINARY2，按请求的列顺序输出 JSON Lines。

## 第一次运行

需要 Python 3.10 或更新版本。CLI 仅使用标准库。在此目录运行：

```sh
python nullspine.py examples/survey.vot --describe
python nullspine.py examples/survey.vot -t stars -c source_id -c flux -c snr
```

```jsonl
{"source_id":101,"flux":null,"snr":null}
{"source_id":102,"flux":[],"snr":6.25}
{"source_id":103,"flux":[1.5,-0.5,4.0],"snr":3.5}
```

单表文件可省略 `-t`。表和列接受 ID、名称及单引号包围的一基序号（如 `'#2'`）。省略 `-c` 提取整行。显式请求的选择器也是 JSON 键名。多表和歧义名称需要显式选择。把文件参数写成 `-` 可从标准输入读取。输出可重定向到文件，每行一个完整的对象。遇到截断或无效结构，进程在标准错误报告问题并以 2 结束，此前可能已经输出完整的行。

## 字节如何成为记录

每行先取 `ceil(N/8)` 个标志字节，FIELD 1 使用首字节最高位，FIELD 9 使用次字节最高位。每列无论是否被提取或有无空标志都推进物理游标。变长数组读取 4 字节大端有符号元素数，再计算有效载荷。bit 数组每字节放 8 位，复数一个元素占一对浮点数。遇到截断时，位置是解码后 STREAM 中的零基字节偏移，行和列均为一基。

支持 VOTable 1.3–1.5 的 12 种基础类型，大端数值、位数组、ASCII/UCS-2、复数、定长与有界/无界变长多维数组。首维变化最快，`2x3` 输出三个含两个元素的列表。多维字符数组的首维组成字符串；浮点特殊值写为 JSON 字符串 `"NaN"`、`"+Inf"` 和 `"-Inf"`。复数为 `[实部,虚部]`。整数与实数的直接 `VALUES null` 按元素应用。对位图标记为空的整个单元不解读载荷。字符保留空格，遇到 NUL 终止符停止取值。非标格式、外链、压缩流、FITS、BINARY、TABLEDATA、元数据引用和物理单位换算不在该提取路径内。示例星表为生成的教学输入。

## 需求与参照

- IVOA 将 BINARY2 用作可逐行传输的天文表序列化，§5.4 建议将缺测的变长列写为零长度，但允许带有效载荷。这里据此验收跨字节掩码、动态行宽和空数组区别。[IVOA VOTable 1.5，§§2.2、5.3–5.5、6](https://www.ivoa.net/documents/VOTable/20250116/REC-VOTable-1.5.html)
- Astropy 文档给出对 VOTable 的读取、序列化与掩码支持。独立对读覆盖标准示意表与含动态行宽的样例，并反向读取 Astropy 自己生成的 BINARY2。[Astropy VOTable Handling](https://docs.astropy.org/en/stable/io/votable/index.html)
- STILTS 用 `tpipe` 和 `keepcols` 组合投影天文表字段，提供真实的批处理操作参照。这里把投影接到 JSONL 管线，定位到物理字段以排查损坏文件。[STILTS tpipe examples](https://www.star.bris.ac.uk/mbt/stilts/sun256/tpipeExamples.html)

## 验证与交付

```sh
python evidence/v0_probe.py
python examples/build.py
python -m unittest discover -s tests -v
python nullspine.py examples/survey.vot -t stars -c source_id -c flux -c snr | diff - examples/expected.jsonl
# 可选：复验独立软件的读写。单独环境安装固定版本。
python -m venv .oracle-env
.oracle-env/bin/pip install astropy==7.2.0
.oracle-env/bin/python tests/astropy_oracle.py
```

- V0 在空变长载荷占据三个字节的九列表上，检查下一行边界和第九列的值。原始游标位置见 [V0 记录](evidence/v0_result.txt)。
- V1 提供多表选择、列投影和诊断。标准图 4 的两行数据按其字段布局重新编码，其中字符串用 NUL 补齐。此样例是依照规范重建的向量。参见[标准示例输出](evidence/figure4.jsonl)、[演示输入](examples/survey.vot)、[双向对读记录](evidence/crossread.txt)。
- 对齐失败的判据是任何后续行的值或结束偏移偏离已知向量。数值对读按 IEEE 单精度展开后的值比较。损坏字节测试核对具体行、列、偏移与所需长度。
- 负责人 `/root/p05`，批次 `20261202-386df166`，P05。入口 `nullspine.py`，行解码 `binary2.py`，离线样例位于 `examples/`。项目目录 `projects/null-spine-table--386df166--p05/`。

## 归档数据的实测与大表导出

Astropy 7.2.0 自带的回归样例保存了两条天文查询。一个 ObsCore 结果使用有长度上限的字符串返回 DataLink 媒体类型。另一份 Gaia DR2 查询返回三个源的坐标、消光量及访问链接。两个解析器的源编号、坐标、消光量和 DataLink 链接均一致；三个历元测光链接的空值处理有差异。归档行的掩码为 `0x14`，第六列已标为空。Null Spine 输出 `null`，Astropy 7.2.0 返回空字符串。运行 `tests/astropy_oracle.py` 可复现。Gaia 的 64 位源编号以十进制整数原样写入 JSONL，后续读取器应支持 64 位整数。[Gaia 查询样例](https://github.com/astropy/astropy/blob/v7.2.0/astropy/io/votable/tests/data/binary2_masked_strings.xml) · [ObsCore 查询样例](https://github.com/astropy/astropy/blob/v7.2.0/astropy/io/votable/tests/data/binary2_variable_length_char.xml)

```sh
python nullspine.py examples/survey.vot -t stars -c source_id -c flux -o stars.jsonl
python evidence/bench_projection.py
```

`-o` 在目标目录暂存结果，验证完行数与文件末尾后一次替换。如最后一行被截断，旧的输出文件仍可使用。默认整行提取使用列 ID 或名称，若重名、无名或名称为保留的 `#N` 形式，就用各自的列序号作为键。显式按名称提取仍要求匹配唯一列。

V3 改用 64 KiB XML 分块。元数据留在内存，选中表的 BINARY2 增量解码到临时文件，允许跳过不读取的列。临时目录需能容纳所选表解码后的大小；实际输出的单行和被选中的数组仍需内存。首行在 XML 解析结束后输出。以下为在 x86_64、CPython 3.12.14 中取出大型像素列**之后**的信噪比，统计 tracemalloc 跟踪的 Python 分配峰值，排除造数、操作系统文件缓存及临时磁盘占用。两种版本均取到 6.25。

| 跳过的像素列 | V1（字节） | V3（字节） |
|---|---:|---:|
| 1 MiB | 3,852,927 | 462,382 |
| 12 MiB | 46,144,053 | 462,358 |

V2 对应[独立首审](reviews/root.md)发现的合法同名列问题，已加入默认提取、显式歧义与真实列名碰撞回归。V3 同时覆盖分块边界、其他表的无效编码、截断时的回滚和待替换文件清理。[V1 内存原始输出](evidence/memory-v1.txt) · [V3 内存原始输出](evidence/memory-v3.txt) · [基准脚本](evidence/bench_projection.py) · [CLI 回归](tests/test_cli.py)
