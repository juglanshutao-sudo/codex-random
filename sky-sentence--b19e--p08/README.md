# Sky Sentence

Sky Sentence 把一台 GNSS 接收机的 NMEA GSV 日志还原成可审核的卫星快照。每一页都能追溯到原句和输入行。导出的 JSON Lines 同时保存缺页、互相矛盾的页、校验失败和接收时间边界。

从项目目录运行。只用 Python 3.10+ 标准库，实际验证环境见 [运行记录](evidence/v1-run.txt)。

```sh
python sky_sentence.py --strict examples/interleaved.log > /tmp/sky.jsonl
python -c 'import json; f=open("/tmp/sky.jsonl"); print([(x["talker_scope"],x["signal"],len(x["snapshot"])) for x in map(json.loads,f) if x["type"]=="episode"])'
python sky_sentence.py --grouping shared-pages examples/trimble-alloy.nmea
python -m unittest discover -s tests -v
```

第一条命令保存三个交错扫描的报告。读回的观测数量依次为 GP 信号 1 的三颗、GP 信号 5 的一颗、GL 信号 1 的一颗。最后一个卫星的信噪比为空。Trimble 示例的末页原样保留，接收校验值 11、计算值 55。共享页号模式只接收前七页的 22 条观测，输出缺页 8。两个原始导出见 [交错流](evidence/v1-interleaved.jsonl) 和 [厂商示例](evidence/v1-trimble.jsonl)。

## 如何读取自己的记录

输入为二进制文件或标准输入（省略路径或传入 `-`）。每物理行一条 NMEA 句，行尾可用 LF 或 CRLF，支持最后一行无换行。可在句首加十进制接收秒和一个 TAB（例如 `1731000000.000000001`），保留到纳秒。GSV 自身无时间戳。未带来源标签的日志应为每台接收机单独运行。具有标准五字符地址的其他 NMEA 句可穿插其中，计入行窗口及接收时钟。

| 情境 | 行为 |
| --- | --- |
| 每个 talker 独立编号 | 默认按 talker 和信号分组。缺省、空字段、0、1、B 分开。 |
| 已知接收机跨星座连续编号 | 选 `--grouping shared-pages`，页按信号汇总，保留每行的 talker 与设备原始卫星 ID。 |
| 已见首页，后续页乱序 | 以页码重排，重复载荷保留输入行清单。冲突载荷保留各版本。 |
| 先遇到尾页、首页重复或计数变化 | 另开周期。已有缺页且新首页声明的总页数和总星数都与旧周期相同时，前后均标记边界不确定。 |
| 久未见尾页 | 每周期最多 `--max-lines 64` 个物理行位置（允许 1–4096）。有接收时钟时，距首条超过 `--span-seconds 2` 也会关闭。时钟倒退和有无时间戳切换会关闭旧周期。 |

每个 `episode` 的 `id` 是首条输入行号。`pages[].variants` 保存可信页的原始载荷、行号与卫星观测。只有页齐、总数相符、身份唯一且无已知分组矛盾时才输出 `snapshot` 数组。零颗卫星的快照为 `[]`。不完整或歧义报告的快照为 `null`，仍可取出原始观测。最后一条 `summary` 给出行数和各状态计数。报告在结束边界输出，因此不同周期可以按关闭顺序出现。

非法行输出带原文的 `diagnostic`，随后继续。超长物理行按 1024 字节封顶并跳过。退出码 0 表示成功读完，`--strict` 在没有接收 GSV、有拒收行、部分或歧义周期时返回 1；参数或 I/O 错误为 2。重定向目标由 shell 创建。使用原始输入的不同路径保存报告。

## 来源标签与多设备汇流

`python sky_sentence.py --strict examples/tagged.nmea` 会从两台设备交错的相同 GP/信号 1 页组中恢复两份快照。查看报告的 `source`、`snapshot` 及 `pages[].variants[].tags`。标签的校验在解码来源和时间之前独立进行，标签错误会保留原行并退回诊断。两台设备的时间可以相差很大，各自的时钟倒退只关闭同源周期，物理行数窗口仍适用于整个输入流。

支持由一对反斜线包住、具有独立 `*hh` 校验的 NMEA TAG block 子集。必填 `s:source` 支持 1–15 位 ASCII 字母数字及 `_.-`，可选 `c:seconds` 使用秒单位且最多九位小数。两个字段可交换顺序。若同时提供行首接收时间和 c，二者必须一致。来源区分大小写，不明、重复或空的标签字段进入诊断；未提供来源标签的记录单独分组。即使选择跨 talker 编号，来源隔离依然生效。带毫秒整数时间单位或组合标签的生产者需要先转为可辨认的日志格式。

## 能力边界

完整状态表示输入在所选规则下自洽。若上个周期丢失尾页，下个周期恰好丢失首页，两个同键周期可能生成相同字节流。相同的首页也可能来自下一次扫描。接收时间和窗口能约束候选组合，无法还原流中从未记录的周期标识。GSV 提供可见卫星，不能推断参与定位的卫星。保留设备使用的 SV 编号，跨星座映射需要设备文档，来自多个接收机的合并日志需要可区分的来源标签。严格接受至多四组四字段观测；有些方言连末尾 SNR 分隔符也省略，此类行会进入诊断。

[需求、参照、来源与许可](docs/sources.md) · [独立评审](reviews/independent.md) · [立项与迭代](docs/iterations.md) · [V0 校验探针](evidence/probe.py)

## 本批次最终验收

版本 V3 的代码、修复项和独立复验记录可按提交追溯。[验收记录](reviews/README.md) · [批次报告](../_lab/batches/20261201-b19e74a3/report.md)
