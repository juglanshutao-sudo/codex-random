# Side Index · 磁带换面索引

把逐面归零的口述史纸本时刻，迁入按面顺序拼接的访问录音。每个位置都可追溯至索引卡和转录日志。编目员可导出所有已唯一定位的条目，并为其余条目查看两种解释各自对应的完整轨迹。

## 用一张卡片试跑

需要 Python 3.9 或更高版本，无第三方依赖。从项目根目录运行：

```sh
python3 side_index.py check examples/river.json examples/river.csv
python3 side_index.py check examples/river.json examples/river.csv --out my-review
python3 side_index.py witness examples/river.json examples/river.csv R05 2A
python3 side_index.py witness examples/river.json examples/river.csv R05 2B
```

示例模拟一次河埠口述史迁移，共两盒四面。第 2 行的 8:00 受后文 1B 锚点限制，只能在 1A；随后 2:00 回绕，只能在 1B。读到第 5 行「河水涨落」，卡片只写了 1:00。两条完整见证分别把它放在 2A 的访问时刻 **00:17:00** 与 2B 的 **00:27:00**。馆员可按这两个时间回听水尺段落。若在转录日志或录音上核实面号，把它填进工作副本的 R05 `side` 栏，记录依据后用新输出目录重算。

查看[已定位清单](examples/review/resolved.csv)、[完整候选与来源](examples/review/review.json)、[R05 在 2A 的轨迹](examples/witness-R05-2A.csv)和[R05 在 2B 的轨迹](examples/witness-R05-2B.csv)。清单只含 5 个已定位条目。两条轨迹各含全部 7 个条目；即使写进见证，待核行仍然只是可能位置。

## 换成自己的资料

1. 复制 [river.json](examples/river.json)，按**访问录音中实际拼接顺序**列出各面。每面填写唯一 `id`、保留音频的实测 `duration`、可回查的 `source`。设置 `access_id` 标识那一版访问录音。
2. 复制 [river.csv](examples/river.csv)，维持卡片的原始顺序。每条给出唯一 `id`、面内时间 `local`、已识别面号 `side`（未知留空）、`title`、`synopsis`（可空）和 `source`。用 CSV 引号包住含英文逗号、引号或换行的文字。UTF-8 编码，支持 BOM。
3. `clock` 声明卡片读数是**保留音频**的面内经过时间。时间可写 M:SS 或 H:MM:SS，支持至毫秒，例如 `1:03.250`。`assembly` 声明访问版严格按清单连续拼接；面之间无空隙、交叉淡化或倒序。条目起点使用半开区间，恰好到面尾已无该面的可播放内容。面可无条目；同面同一时刻可重复索引。

纸本磁带圈数、剪去片头后的原时码、整理时重排的访谈主题与含插播的发布录音都需要先完成额外的时间对齐。工具不会从波形识别主题，也没有读入音频验证转录日志。保存为 CSV 的原转录文本按原样保留，使用电子表格打开外来转录时建议按文本列导入。

## 处理矛盾

```sh
python3 side_index.py check examples/river.json examples/conflict.csv --out my-conflict
```

若同一份卡片要求 R06 在 1A，而 R05 已经必须位于 2A 或 2B，第一处无法继续的是 R06。命令列出 R05 最后可达的面，并逐面写明排除因素。首先回查 R06 的面号、R05 的局部读数、相邻锚点和清单顺序；工具不会自动改写来源。报告指出断裂位置，不能据此断定 R06 是抄错的那一行。[矛盾报告](examples/contradiction/review.json)

退出码 0 表示索引存在完整解释（可能含歧义），1 表示无解，2 表示输入、输出或见证请求无效。新输出目录包含 `resolved.csv` 和 `review.json`。无解时 CSV 仅有表头；JSON 提供首个无解前缀的末行、前一行的可达面和逐面原因。输出目录的父目录须存在。命令拒绝覆盖既有输出。两个输入的 SHA-256 均写入 JSON，校对时请使用同一套输入。

## 可复核的算法

用下标按清单编号。某行可取某面，需同时满足面内时刻范围、已知面号和顺序。相邻行的面号可跳过任意个空面；若时刻减少，后行的面号必须严格增加。

从头计算每行的前缀可达面。最小可达前驱提供下一行的下界；若局部时钟回绕，下界再加一。从末行反向筛掉接不到任何完整后缀的面。由于转移由序关系决定，最大可行后继给出上一行的上界。合并可行前缀和后缀即可得到完整轨迹。每个候选的见证沿可行面集向两侧选择合法邻接面；同一行在不同轨迹中的候选不可任意混搭。核心求解最多扫描条目数乘以面数次，最坏存储规模也为两者乘积。

## 验证与版本

```sh
python3 versions/v0/probe.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

- [V0 冻结假设与通过条件](versions/v0/PLAN.md)，[900 个穷举案例的探查结果](versions/v0/result.jsonl)。
- V1 加入毫秒解析、清单/索引校验、来源、可定位子集的 CSV 迁移以及完整轨迹导出。以 750 个独立随机小例穷举所有序列，逐行对照候选并核验每条见证；无解例核验首个不可达前缀。[原始测试记录](evidence/v1-tests.txt) · [运行结果](evidence/v1-check.txt) · [矛盾复现](evidence/v1-contradiction.txt)。
- [需求观察、三项参照和使用边界](RESEARCH.md)。本工具输出供人复核的 CSV/JSON，未验证 OHMS、Aviary 或 Omeka 导入。本机完整运行环境见 [runtime.txt](evidence/runtime.txt)。

### 携带见证交接给另一位编目员

V2 起见证 CSV 的每行以 `record_type=hypothetical_witness` 标识整条假设轨迹。`fixed_entry` 与 `fixed_side` 记录所选条件；`candidate_status` 与 `candidate_count` 是固定条件之前该行的全局状态；两个 SHA-256 绑定原清单及索引。可按 `candidate_status=ambiguous` 查看仍需核听的位置。[独立审查意见](docs/reviews/V1.md) · [V2 修正及复测](versions/v2/CHANGES.md)

## 优先拿哪几张卡回查

```sh
python3 side_index.py check examples/loc-ryj4339.json examples/loc-synthetic-cards.csv --out loc-check
```

第 11 张卡首次无法接续。取出 **C09 至 C11** 就能重现断裂：4:00、3:00、2:00 连续两次回绕，但只有两面。C09 之前八张卡均可先收起。继续查余下卡片，C13 的 30:23 恰在最长一面的结束点，C15 的 30:24 则越过最长面尾，各自一张就能复现矛盾。两面时长来自美国国会图书馆 RYJ 4339 目录；卡片和拼接全为模拟。[完整复核结果](examples/loc-review/review.json) · [来源与适用范围](RESEARCH.md)

`review.json` 的 `conflict.intervals.first_prefix_core` 给出首次断裂所需的最短末段，`shortest_windows` 列出整份索引中并列最短的所有独立矛盾段。每段的行号是去掉 CSV 表头后的**条目序号**，两端均包含。取出任一段，在原清单上单独运行依然矛盾；这些段给出要一起核对的凭据，无法判断是谁抄错。修正转录后，重新检查整份索引。

诊断对每个条目、每个面维护「落在该面时最早能从哪张卡开始」。去除可行轨迹前面的卡片仍可行，因而比最早可行起点再早一张，就是以当前行结尾的最短失败段。上下两行的面序前缀最小值足以更新状态。对 N 张卡和 S 个面，额外扫描耗时 O(N × S)，工作数组 O(S)；如需返回 K 个并列区间，另占 O(K)。终端列出前三段，JSON 保留全部。

在本机 Python 3.12.14 的末卡越界样本中，1,200 张、8 面的单次扫描中位数为 **2.36 ms**，从每张卡重新搜索为 **106.88 ms**。10,000 张、32 面的单次扫描为 **74.18 ms**。这些计时仅覆盖区间诊断，排除了读盘和结果序列化。600 个随机小例另对照全部子段、全部有序面号轨迹，查验最短区间与所有并列项。[复跑脚本](benchmarks/intervals.py) · [三次实测原值](evidence/v3-scale.jsonl) · [V0—V3 迭代记录](docs/iterations.md)

```sh
PYTHONDONTWRITEBYTECODE=1 python3 benchmarks/intervals.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```
