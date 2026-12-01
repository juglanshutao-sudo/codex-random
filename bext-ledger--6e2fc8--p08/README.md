# 声档台账 · BEXT Ledger

给接收数字录音移交包的档案员。交出前从 Broadcast WAVE 生成 CSV 台账，收到副本后按嵌入的 `OriginatorReference` 对账。回执会分别列出路径、BEXT 字段、PCM 格式及原始音频字节的变化。源文件始终以只读方式打开。

## 一分钟试用

在本目录运行。CLI 和演示所需的文件已经随附。运行时仅用 Python 3.10+ 标准库，在 Linux / Python 3.12.14 上验证。

```sh
python3 ledger.py snapshot examples/pier/deposit > /tmp/pier-baseline.csv
python3 ledger.py audit /tmp/pier-baseline.csv examples/pier/deposit
python3 ledger.py audit /tmp/pier-baseline.csv examples/pier/delivery > /tmp/pier-receipt.json
python3 -m json.tool /tmp/pier-receipt.json
```

第一次核验给出五个 `verified`，退出 0。第二次预期退出 1。打开回执可核对下面的移交记录。[现成 CSV](examples/pier.csv) · [现成回执](examples/receipt.json)

| 馆藏号 | 交接员应看到的证据 |
|---|---|
| REEL-001 | bell.wav 移到 shelf-B/bell master.WAV，摘要和字段相同 |
| REEL-002 | description 从 Loading gate 改为 Gate, catalog corrected |
| REEL-003 | 仍为 2,000 字节，只有 PCM 的 SHA-256 改变 |
| REEL-004 | 接收包中两个文件带同一编号，列出双方路径，须人工解歧 |
| REEL-005 | 台账有记录，接收包无匹配编号 |
| REEL-TEST | 接收包有一份台账以外的试音 |

## 用在自己的移交包

1. 发送方将一批已赋馆藏号的 BWF 单独归档，运行 `snapshot DIRECTORY`，将完整标准输出保存为新 CSV。基线字段可以在保留原件的工作副本中编辑，再用于复核预期著录值。CSV 保留引号、逗号和多行编码历史，数字串按文本导入表格。
2. 接收方运行 `audit CATALOG.csv RECEIVED_DIR`。路径字段只是相对于所选目录的定位标签。文件搬动、改名均可识别。身份按当前批次中的编号精确匹配，区分大小写。跨机构可能重复的编号应分批核验。换号会产生一条缺件和一条新增，交由人工核实。
3. 保留 JSON 回执。每项差异给出发送值和接收值。先处理 `read_errors` 再判定缺件。只发生改名时退出 0，资产或字段差异、重复和无号退出 1，读取不完整或输入无效退出 2。遇到坏文件仍能在回执中查看成功读取的其他文件。基线中遇到坏件、重复或空号时整份拒绝，标准错误会给出定位线索。使用新的输出路径；shell 的 `>` 会先截断已有文件。

## 字段和格式边界

- 文件发现递归匹配后缀 `.wav`、`.bwf`，忽略大小写。目录软链不会递归，WAVE 文件软链报错。构建基线要求至少一份可读资产。空接收目录会报告全批缺件。
- 读小端 RIFF/WAVE 的单一 `fmt `、`bext` 和 `data` 块，允许其他块、任意顺序与奇数字节填充。整数 PCM 支持 8、16、24、32 位容器和 PCM 的 WAVE_FORMAT_EXTENSIBLE。比较声道数、采样率、容器宽度、有效位数和声道掩码。缺失块、重复关键块、截断、块越界、非整数 PCM 或不完整采样帧导致错误。
- 只对 `data` 负载求 SHA-256，每次最多读 1 MiB。摘要覆盖按原顺序存储的字节；调整声道布局或采样率但复制同一负载时，`format_changed` 单独提示。它不衡量听觉相似度。
- BEXT v0–v2 的 ASCII 文本、64 位采样时间参考、版本、相应版本的 UMID 和响度、最长 1 MiB 的编码历史参与比较。`loudness_raw` 依序保存响度值、响度范围、最大真峰值、最大瞬时响度、最大短时响度的有符号原始整数；32767 为该值未设置。CSV 表头由 snapshot 给出，所有列均须保留。可调整列顺序。严格读取 CSV 以避免漏核验字段。
- 结论覆盖台账中的字段和音频负载。LIST/INFO、cue/iXML、填充字节、保留字段、全部容器字节及整体文件真实性均超出本版核验范围。身份来自双方约定的可信基线，未做签名或自动修复。V1 的 RIFF 使用 32 位长度，RF64/BW64 和浮点编码未包含在 V1 支持范围。

## 实测与复现

```sh
python3 -B -m unittest discover -s tests -v
```

常规测试离线运行。覆盖双侧撞号、同长负载改变、格式改变但音频字节不变、奇数块填充、损坏后重新提交、多行 CSV、空号和逐文件错误。调研记录中另有用 FADGI 原始录音重演移交的方法、库与程序版本及原始输出。[工作流与参照](SOURCES.md) · [迭代记录](STAGES.md) · [真实样本回执](evidence/field-sample.json)

随附 pier 目录为原创虚构交接场景，音频为 FFmpeg 生成的短测试音。示例是读写核验夹具，并非现场录音。可用 FFmpeg 7.1.5 和 `python3 examples/make_demo.py /tmp/empty-pier-demo` 在空目录中重新生成。公开 FADGI 录音按来源下载复验，不随项目分发。

项目标识 `20261201-atlas-6e2fc8-P08`，负责人 `/root/p08`，目录 `bext-ledger--6e2fc8--p08`。
