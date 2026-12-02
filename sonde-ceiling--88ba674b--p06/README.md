# 探空对流层顶复核 · Sonde Ceiling

面向检查历史探空档案的气象研究人员。给定一站的 IGRA 2 探空文件，按次独立判读第一热力对流层顶，查清与台站原报相差多少米，以及哪一条实测温度排除了较低的候选层。可离线运行，只需 Python 3.10 或更新版本的标准库。

## 跑一趟真实探空

在本目录运行以下命令。随附样本为美国 Corpus Christi 站 2026 年 1 月 1 日 00 UTC 的完整记录。

```sh
python3 sonde.py samples/corpus-christi-20260101-00.txt --at 14764
python3 sonde.py samples/corpus-christi-20260101-00.txt --format jsonl --at 14764 --output report.jsonl
python3 -m json.tool report.jsonl
```

200 m 网格的第一个合格层在 **14800 m**。原报在第 138 行，位势高度 **14764 m**；复算高出 **36 m**。单独探测 14764 m 也能通过，最陡平均直减率在 14851 m 达到 1.149 °C/km。可回看第 139 行的温度 −76.7 °C。再试 `--at 14600`，候选位置上方 4 m 的原始层给出 7.143 °C/km，即使到 2 km 终点的平均直减率仅 −0.801 °C/km，该候选依然被否定。[原始探空](samples/corpus-christi-20260101-00.txt) · [保存的逐次报告](evidence/sample.jsonl)

## 查一批，或钻取某个高度

```sh
python3 sonde.py USM00072251-data-beg2026.txt.zip --output all.tsv
python3 sonde.py USM00072251-data-beg2026.txt.zip --date 2026-01-01 --hour 0 --at 14600 --trace --levels --format jsonl --output selected.jsonl
python3 sonde.py samples/corpus-christi-20260101-00.txt --step 250 --max-gap 800
```

- 文本或 ZIP 内单个 .txt 成员按释放次序读取。日期与小时使用报头名义 UTC 时间，`--hour 99` 匹配时间未知。RELTIME 原值另存，例如该样本为 2300。给定 `--output` 时，整份输入读完才替换输出文件。空选集、层数不足、格式错误、输入输出同名均以退出码 2 报错。
- 默认输出制表符表格。站报高度按原始行序列出，`missing` 表示该标记缺高度。高度差取“最低通过网格高度减已报最低高度”。如果任一站报缺高度，差值留空。遇到 `earlier_unresolved` 时，差值只应用于已找到的候选。
- JSONL 每行对应一次探空。查看 `pass_evidence`、`last_rejected`、`first_unresolved` 或指定高度的 `probe`。每处列出可算的局地、最大与终点直减率。展开 `base_rows`、`witness.rows`、`barrier.rows` 可查原始行号、行文、压力、温度、旗标或缺层区间两端。`--trace` 保存所有实际检过的候选直至首个通过；`--levels` 另存全部原始层，含缺值和同高冲突。多次 JSONL 应逐行读取。

| 状态 | 解释 |
|---|---|
| `first_confirmed` | 有完整的 2 km 证据，且本搜索网格上所有更低候选都已否定。 |
| `earlier_unresolved` | 找到了有完整证据的合格层，但至少一个更低候选因资料不足仍悬而未决。 |
| `insufficient_coverage` | 没有检出合格层，至少一个网格候选仍悬而未决。 |
| `none_on_grid` | 在当前网格上所有候选均有反证。 |

## 算法与边界

1. 按报头 NUMLEV 消耗原始层。GPH 使用海平面以上位势米，TEMP 从十分之一摄氏度转换。-8888 表示质检剔除，-9999 表示原本缺测。仅使用高度与温度俱全的层。旗标 A、B 和空格表示不同的气候学检查覆盖，保留并接受其有效数值。压力不能代替缺失的位势高度。LVLTYP2=2 只参与最后的站报对照。
2. 按高度排序。同高同温层共享一个结点，返回结点时附上各条原行。同高异温位置成为阻断点。超过 `--max-gap`（默认 1000 m）的相邻有效结点也阻断插值。缺测行本身不必截断，关键是余下有效结点的间距。不得外推。
3. 默认候选为 5000、5200、…、22000 m，实际网格由 5000 m 加整数倍步长构成。判读每个候选上方完整的 2000 m，最高候选可用到 24000 m 观测。温度在相邻结点间线性插值。局地直减率取向上第一线段的斜率并反号。以候选为起点，在所有原始结点和 2 km 精确端点求平均直减率；在分段直线内该平均值单调或恒定，故这些端点覆盖整段最大值。两条件均须 ≤2 °C/km，浮点运算容差 10⁻⁹ °C/km。证据中同最大值的结点择先。
4. 缺上边界、存在超距、同高矛盾或窗口前端无资料，且已知前缀没有反证时标为无法判定。已观测部分出现超限即可否定候选。局地通过但中间点过冷，是只看终点会遗漏的失效模式。算法能确认声明的网格与连续插值窗口，未采样到的结构与较粗的网格都能改变结果；台站标记也受观测和编码影响。

## 依据与复现

- NOAA 的格式表定义了 NUMLEV、两个层类、位势高度、温度、旗标和两个缺测哨兵；本工具据此逐行回溯。[IGRA v2.2 定宽规范](https://www.ncei.noaa.gov/pub/data/igra/data/igra2-data-format.txt)
- Xian 与 Homeyer（2019）将 IGRA 剖面插值到 200 m、使用 5–22 km 范围，并用 Corpus Christi 个例说明垂直分辨率的影响。本工具采用相同的默认候选间距与范围，在网格间额外保留原始温度折点以核查反证；只研究第一热力对流层顶。[论文 §2.2–2.3](https://acp.copernicus.org/articles/19/5661/2019/acp-19-5661-2019.html)
- NOAA NCEI 提供单站历史档案及年内更新。这里将最新档案按名义时间筛选，可保留量测与所有已报层作逐次对照。[NCEI 产品说明](https://www.ncei.noaa.gov/products/weather-balloon/integrated-global-radiosonde-archive)

工作流验收包括恢复 371 层及 14764 m 站报，人工剖面与独立逐米枚举一致，压缩与文本输入相符，资料薄弱时明确未判定，并可重新打开逐次证据。与同库水位传感器的气压补偿项目相比，本项目分析单次气球垂直温度序列。[实测来源与提取](samples/SOURCE.md) · [阶段记录与验证命令](evidence/STAGES.md) · [全年实测对照](evidence/2026-station.tsv)

项目 20261202-88ba674b-P06，负责人 /root/p06。程序、测试、人工剖面和文字说明为本项目编写；实测记录归属与引用见来源记录。
